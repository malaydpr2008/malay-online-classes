"""Alerts (FR-005): Telegram at once, and email for the few that matter. One wording for both."""

from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from accounts.tasks import send_email
from telegram import messages, texts

from . import addresses
from .models import Institute, Person, Registration, Role, Student, StudentAccess

ROLE_WORDS: dict[str, tuple[str, str]] = {
    Role.HEAD.value: ("Head", "प्रमुख"),
    Role.FRONT_DESK.value: ("Front desk", "फ़्रंट डेस्क"),
    Role.PAGE_MANAGER.value: ("Page manager", "पेज प्रबंधक"),
    Role.TEACHER.value: ("Teacher", "शिक्षक"),
}


def role_words(roles: list[str], language: str) -> str:
    return ", ".join(ROLE_WORDS[role][language == "hi"] for role in roles)


def _tell(user: User, key: str, *, email: bool = True, **params: str) -> None:
    messages.to_member(user, key, **params)
    if not email:
        return
    language = user.preferred_language
    subject = texts.text(f"{key}_subject", language, **params)
    body = texts.text(key, language, **params)
    transaction.on_commit(
        lambda: send_email.delay(
            subject=" ".join(subject.split()),
            body=f"{body}\n",
            to=[user.email],
            from_email=settings.DEFAULT_FROM_EMAIL,
        )
    )


def application(institute: Institute) -> None:
    """To the owner: every Super Admin."""
    url = f"{settings.SITE_URL}{reverse('setu:institute', args=[institute.pk])}"
    for owner in User.objects.filter(is_superuser=True, is_active=True):
        _tell(owner, "setu_applied", name=institute.name, city=institute.city, url=url)


def decision(institute: Institute, key: str) -> None:
    """To the applicant: `setu_approved` or `setu_declined`."""
    user = institute.applied_by
    if user is None:
        return
    page = (
        addresses.work(institute.slug)
        if key == "setu_approved"
        else addresses.apply(institute.slug)
    )
    url = texts.site_url(page, user.preferred_language)
    _tell(user, key, name=institute.name, reason=institute.reason, url=url)


def heads(institute: Institute) -> list[User]:
    people = Person.objects.of(institute).filter(
        roles__contains=[Role.HEAD.value], user__is_active=True
    )
    return [person.user for person in people.select_related("user")]


def page_sent(institute: Institute) -> None:
    """To the owner: a public page waits for the check."""
    url = f"{settings.SITE_URL}{reverse('setu:institute', args=[institute.pk])}"
    for owner in User.objects.filter(is_superuser=True, is_active=True):
        _tell(owner, "setu_page_sent", name=institute.name, url=url)


def page_checked(institute: Institute, key: str, reason: str = "") -> None:
    """To the heads and page managers: `setu_page_live` or `setu_page_returned`."""
    people = Person.objects.of(institute).filter(
        roles__overlap=[Role.HEAD.value, Role.PAGE_MANAGER.value], user__is_active=True
    )
    for person in people.select_related("user"):
        language = person.user.preferred_language
        page = addresses.public(institute)
        if key == "setu_page_returned":
            page = addresses.work(institute.slug, "page")
        url = texts.site_url(page, language)
        _tell(person.user, key, name=institute.name, reason=reason, url=url)


def state(institute: Institute, key: str) -> None:
    """To the heads: `setu_paused` or `setu_resumed`."""
    for head in heads(institute):
        url = texts.site_url(addresses.work(institute.slug), head.preferred_language)
        _tell(head, key, name=institute.name, reason=institute.reason, url=url)


def joined(person: Person) -> None:
    """To the other heads, so that a link which went to the wrong person is noticed (R7)."""
    institute = person.institute
    for head in heads(institute):
        if head.pk == person.user_id:
            continue
        language = head.preferred_language
        _tell(
            head,
            "setu_joined",
            email=False,
            person=f"{person.user.full_name} ({person.user.email})".strip(),
            name=institute.name,
            roles=role_words(person.roles, language),
            url=texts.site_url(addresses.work(institute.slug, "people"), language),
        )


# ── Registrations (slice 025, research R6): no text names the student ────────────────────────

EMAILS_TO = 3  # heads
EMAILS_A_DAY = 30  # per institute: the website can send 300 a day in all


def office(institute: Institute) -> list[User]:
    """Heads first, then the front desk."""
    people = Person.objects.of(institute).filter(
        roles__overlap=[Role.HEAD.value, Role.FRONT_DESK.value], user__is_active=True
    )
    found = sorted(people.select_related("user"), key=lambda person: not person.is_head)
    return [person.user for person in found]


def registration(row: Registration) -> None:
    institute = row.institute
    since = timezone.now() - timedelta(days=1)
    today = Registration.objects.of(institute).filter(created_at__gt=since).count()
    emails = {user.pk for user in heads(institute)[:EMAILS_TO]} if today <= EMAILS_A_DAY else set()
    for user in office(institute):
        url = texts.site_url(
            addresses.work(institute.slug, "registrations"), user.preferred_language
        )
        _tell(user, "setu_reg_new", email=user.pk in emails, name=institute.name, url=url)


def registration_state(row: Registration, key: str, *, email: bool = False) -> None:
    """To the person who sent it."""
    if row.sent_by is None:
        return
    url = texts.site_url(addresses.work(), row.sent_by.preferred_language)
    _tell(row.sent_by, key, email=email, name=row.institute.name, reason=row.reason or "-", url=url)


def batch(student: Student) -> None:
    """To the student and the parents who are connected."""
    for access in StudentAccess.objects.of(student.institute).filter(student=student):
        url = texts.site_url(addresses.work(), access.user.preferred_language)
        _tell(access.user, "setu_batch", email=False, name=student.institute.name, url=url)
