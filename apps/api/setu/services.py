"""What can happen to an institute and its people. Every rule is here; the API and the owner's
pages only call it.

Whatever could take the last head away locks the institute's row first (research R8).
"""

from __future__ import annotations

import hashlib
import secrets
from collections.abc import Mapping
from datetime import timedelta
from typing import Any

from django.db import transaction
from django.utils import timezone

from accounts.models import User
from cms import revalidate
from core.slugs import free_slug, slug_from
from institute.paths import child_slugs
from telegram.access import reaches

from . import addresses, notify, papers
from .access import may_apply
from .models import Institute, Invite, Person, Record, Role, in_order

INVITE_TTL = timedelta(days=7)
SLUG_MAX = 60
# Words of the old /setu/… pages; `addresses.RESERVED` holds those of /institute/… (slice 026c)
TAKEN_SLUGS = frozenset({"apply", "invite", "new", "help", "join", "my", "open"})
APPLICATION_FIELDS = ("kind", "name", "city", "address", "phone", "teaches")
DETAIL_FIELDS = ("city", "address", "phone", "teaches")

Status = Institute.Status
Action = Record.Action
Paper = tuple[bytes, str]  # content, kind


class Refused(Exception):
    """A rule says no. `code` is what the website has words for."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _note(
    institute: Institute,
    action: str,
    actor: User | None,
    subject: User | None = None,
    **detail: Any,
) -> None:
    Record.objects.create(
        institute=institute, action=action, actor=actor, subject=subject, detail=detail
    )


def _locked(institute: Institute) -> Institute:
    return Institute.objects.select_for_update().get(pk=institute.pk)


# ── Applying ─────────────────────────────────────────────────────────────────────────────────


def _address_for(name: str) -> str:
    """Free among institutes, the old `/setu/…` words, and all of `/institute/…` (026c US4)."""
    taken = TAKEN_SLUGS | addresses.RESERVED | child_slugs()

    def is_free(slug: str) -> bool:
        return slug not in taken and not Institute.objects.filter(slug=slug).exists()

    return free_slug(slug_from(name, SLUG_MAX) or "institute", is_free, SLUG_MAX)


@transaction.atomic
def apply(user: User, values: Mapping[str, str], paper: Paper) -> Institute:
    if not may_apply(user):
        raise Refused("not_open")
    if not reaches(user):
        raise Refused("telegram_missing")
    User.objects.select_for_update().get(pk=user.pk)  # two taps on Send: one application
    if Institute.objects.filter(applied_by=user, status=Status.WAITING).exists():
        raise Refused("already_waiting")
    institute = Institute.objects.create(
        slug=_address_for(values["name"]),
        applied_by=user,
        **{field: values[field] for field in APPLICATION_FIELDS},
    )
    papers.keep(institute, paper)
    _note(institute, Action.APPLIED, user)
    notify.application(institute)
    return institute


@transaction.atomic
def correct(
    institute: Institute, user: User, values: Mapping[str, str], paper: Paper | None
) -> Institute:
    """The applicant sends a waiting or declined application again (FR-006)."""
    User.objects.select_for_update().get(pk=user.pk)
    institute = _locked(institute)
    if institute.status not in (Status.WAITING, Status.DECLINED):
        raise Refused("already_decided")
    was_declined = institute.status == Status.DECLINED
    others = Institute.objects.filter(applied_by=user, status=Status.WAITING)
    if was_declined and others.exists():
        raise Refused("already_waiting")
    for field in APPLICATION_FIELDS:
        setattr(institute, field, values[field])
    if was_declined:
        institute.status, institute.reason = Status.WAITING, ""
        institute.applied_at = timezone.now()
        institute.decided_at = institute.decided_by = None
    institute.save()
    if paper is not None:
        papers.keep(institute, paper)
    _note(institute, Action.CORRECTED, user)
    if was_declined:
        notify.application(institute)
    return institute


# ── The owner decides ────────────────────────────────────────────────────────────────────────


def _decide(institute: Institute, owner: User, status: str, reason: str = "") -> None:
    institute.status, institute.reason = status, reason
    institute.decided_by, institute.decided_at = owner, timezone.now()
    institute.save()


@transaction.atomic
def approve(institute: Institute, owner: User) -> Institute:
    institute = _locked(institute)
    if institute.status != Status.WAITING:
        raise Refused("already_decided")
    if institute.applied_by is None:
        raise Refused("applicant_gone")
    _decide(institute, owner, Status.APPROVED)
    Person.objects.create(institute=institute, user=institute.applied_by, roles=[Role.HEAD.value])
    _note(institute, Action.APPROVED, owner)
    notify.decision(institute, "setu_approved")
    return institute


@transaction.atomic
def decline(institute: Institute, owner: User, reason: str) -> Institute:
    institute = _locked(institute)
    if institute.status != Status.WAITING:
        raise Refused("already_decided")
    if not reason:
        raise Refused("reason_missing")
    _decide(institute, owner, Status.DECLINED, reason)
    _note(institute, Action.DECLINED, owner, reason=reason)
    notify.decision(institute, "setu_declined")
    return institute


@transaction.atomic
def pause(institute: Institute, owner: User, reason: str) -> Institute:
    institute = _locked(institute)
    if institute.status != Status.APPROVED:
        raise Refused("not_open")
    if not reason:
        raise Refused("reason_missing")
    institute.status, institute.reason = Status.PAUSED, reason
    institute.save()
    _note(institute, Action.PAUSED, owner, reason=reason)
    if institute.brand_centre:
        revalidate.schedule()  # the door on /institute shows Register only while it is open
    notify.state(institute, "setu_paused")
    return institute


@transaction.atomic
def resume(institute: Institute, owner: User) -> Institute:
    institute = _locked(institute)
    if institute.status != Status.PAUSED:
        raise Refused("not_paused")
    institute.status, institute.reason = Status.APPROVED, ""
    institute.save()
    _note(institute, Action.RESUMED, owner)
    if institute.brand_centre:
        revalidate.schedule()  # the door on /institute shows Register only while it is open
    notify.state(institute, "setu_resumed")
    return institute


@transaction.atomic
def rename(institute: Institute, owner: User, name: str) -> Institute:
    """The address on the website stays: links and printed papers use it."""
    institute = _locked(institute)
    if not name:
        raise Refused("name_missing")
    old, institute.name = institute.name, name[:120]
    institute.save()
    _note(institute, Action.RENAMED, owner, old=old, new=institute.name)
    return institute


# ── Shreeji Tutorials' own centre (slice 026c, ADR-0020) ─────────────────────────────────────


@transaction.atomic
def mark_brand_centre(institute: Institute, owner: User | None) -> Institute:
    """The brand's own centre: its form opens from /institute. One at most; marking moves it."""
    institute = _locked(institute)
    if institute.status != Status.APPROVED:
        raise Refused("not_open")
    if institute.brand_centre:
        return institute
    _clear_centre(owner)
    institute.brand_centre = True
    institute.save(update_fields=["brand_centre"])
    _note(institute, Action.BRAND_CENTRE_SET, owner)
    revalidate.schedule()  # the door on /institute is a cached CMS page
    return institute


@transaction.atomic
def clear_brand_centre(owner: User | None) -> None:
    _clear_centre(owner)
    revalidate.schedule()


def _clear_centre(owner: User | None) -> None:
    for marked in Institute.objects.select_for_update().filter(brand_centre=True):
        marked.brand_centre = False
        marked.save(update_fields=["brand_centre"])
        _note(marked, Action.BRAND_CENTRE_CLEARED, owner)


def brand_centre() -> Institute | None:
    """The marked centre while it is open; nothing otherwise."""
    return Institute.objects.filter(brand_centre=True, status=Status.APPROVED).first()


# ── The heads look after their institute ─────────────────────────────────────────────────────


@transaction.atomic
def change_details(institute: Institute, by: User, values: Mapping[str, str]) -> Institute:
    institute = _locked(institute)
    changed = [f for f in DETAIL_FIELDS if f in values and values[f] != getattr(institute, f)]
    if changed:
        for field in changed:
            setattr(institute, field, values[field])
        institute.save()
        _note(institute, Action.DETAILS_CHANGED, by, fields=changed)
    return institute


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@transaction.atomic
def invite(
    institute: Institute, by: User, name: str, roles: list[str], *, from_owner: bool = False
) -> tuple[Invite, str]:
    """The invitation and its token, which is never stored and shown this one time."""
    token = secrets.token_urlsafe(24)
    row = Invite.objects.create(
        institute=institute,
        name=name,
        roles=in_order(roles),
        digest=digest(token),
        expires_at=timezone.now() + INVITE_TTL,
        made_by=by,
    )
    action = Action.HEAD_LINK if from_owner else Action.INVITED
    _note(institute, action, by, roles=row.roles)
    return row, token


@transaction.atomic
def withdraw(row: Invite, by: User) -> None:
    _note(row.institute, Action.INVITE_WITHDRAWN, by, roles=row.roles)
    row.delete()


def open_invite(token: str) -> Invite | None:
    row = Invite.objects.with_digest(digest(token)).first()
    return row if row is not None and row.institute.was_approved else None


@transaction.atomic
def accept(token: str, user: User) -> Person:
    """The first who presses Accept is in; roles come on top of those the person has."""
    found = open_invite(token)
    if found is None:
        raise Refused("invite_gone")
    institute = _locked(found.institute)
    row = Invite.objects.of(institute).filter(pk=found.pk).first()
    if row is None:  # somebody was quicker
        raise Refused("invite_gone")
    person = Person.objects.of(institute).filter(user=user).first()
    if person is None:
        person = Person(institute=institute, user=user, roles=[])
    person.roles = in_order([*person.roles, *row.roles])
    person.save()
    row.delete()
    _note(institute, Action.JOINED, user, user, roles=person.roles)
    notify.joined(person)
    return person


def _keeps_a_head(institute: Institute, without: Person) -> None:
    heads = Person.objects.of(institute).filter(
        roles__contains=[Role.HEAD.value], user__is_active=True
    )
    if not heads.exclude(pk=without.pk).exists():
        raise Refused("last_head")


def _again(institute: Institute, person: Person) -> Person:
    """The person as they are now, inside the institute's lock."""
    row = Person.objects.of(institute).filter(pk=person.pk).select_related("user").first()
    if row is None:
        raise Refused("person_gone")
    return row


@transaction.atomic
def change_roles(person: Person, by: User, roles: list[str]) -> Person:
    institute = _locked(person.institute)
    person = _again(institute, person)
    wanted = in_order(roles)
    if not wanted:
        raise Refused("role_missing")
    if person.is_head and Role.HEAD not in wanted:
        _keeps_a_head(institute, without=person)
    if wanted != person.roles:
        person.roles = wanted
        person.save(update_fields=["roles"])
        _note(institute, Action.ROLES_CHANGED, by, person.user, roles=wanted)
    return person


@transaction.atomic
def remove(person: Person, by: User) -> None:
    """Taken out by a head, or gone by themselves."""
    institute = _locked(person.institute)
    person = _again(institute, person)
    if person.is_head:
        _keeps_a_head(institute, without=person)
    action = Action.LEFT if person.user_id == by.pk else Action.REMOVED
    _note(institute, action, by, person.user, roles=person.roles)
    person.delete()
