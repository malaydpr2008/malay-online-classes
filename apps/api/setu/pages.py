"""The public page (slice 025 US5): the institute writes, the owner looks, then everybody reads.

draft → waiting → live | returned. A change starts again at draft; what was public stays public.
"""

from __future__ import annotations

import io
from collections.abc import Mapping
from datetime import timedelta
from typing import Any

from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from django.utils import timezone
from PIL import Image

from accounts.models import User

from . import notify, papers
from .form import Wrong
from .models import Institute, PagePicture, PublicPage, Record
from .services import Refused, _locked, _note

State = PublicPage.State
LOGO_SIDE = 480
PICTURE_SIDE = 1280
MAX_FILES = 30  # with the ones that were replaced and not yet cleaned away
EMPTY: dict[str, Any] = {
    "about": "",
    "hours": "",
    "whatsapp": "",
    "teachers": [],
    "teachers_agreed": False,
    "logo": None,
    "pictures": [],
}


def page_of(institute: Institute) -> PublicPage:
    """Not saved yet when nobody has written one."""
    return PublicPage.objects.of(institute).first() or PublicPage(institute=institute)


def content(page: PublicPage) -> dict[str, Any]:
    return {**EMPTY, **page.draft}


def _used(*versions: Mapping[str, Any] | None) -> set[int]:
    found: set[int] = set()
    for version in versions:
        if version:
            found.update(row["id"] for row in version.get("pictures", []))
            if version.get("logo"):
                found.add(version["logo"])
    return found


def shown(institute: Institute, version: Mapping[str, Any]) -> dict[str, Any]:
    """One version as a visitor sees it. Address and phone are always the ones of today."""
    files = {row.pk: row for row in PagePicture.objects.of(institute).defer("content")}
    logo = files.get(version.get("logo") or 0)
    return {
        "about": version["about"],
        "hours": version["hours"],
        "whatsapp": version["whatsapp"],
        "address": institute.address,
        "phone": institute.phone,
        "teachers": version["teachers"],
        "logo": logo.size() if logo else None,
        "pictures": [
            {**files[row["id"]].size(), "text": row["text"]}
            for row in version["pictures"]
            if row["id"] in files
        ],
    }


def public(institute: Institute) -> dict[str, Any] | None:
    page = page_of(institute)
    return shown(institute, page.live) if page.live else None


def public_picture(institute: Institute, pk: int) -> PagePicture | None:
    if pk not in _used(page_of(institute).live):
        return None
    return PagePicture.objects.of(institute).filter(pk=pk).first()


# ── The institute writes ─────────────────────────────────────────────────────────────────────


@transaction.atomic
def save(institute: Institute, values: Mapping[str, Any]) -> PublicPage:
    """A page that waits for the check is taken back by a change; it has to be sent again."""
    institute = _locked(institute)
    page = page_of(institute)
    fresh = {**EMPTY, **values}
    if fresh["teachers"] and not fresh["teachers_agreed"]:
        raise Wrong({"teachers_agreed": "teachers_agreed"})
    own = PagePicture.objects.of(institute)
    known = dict(own.values_list("pk", "kind"))
    if fresh["logo"] and known.get(fresh["logo"]) != PagePicture.Kind.LOGO:
        raise Refused("picture_gone")
    if any(known.get(row["id"]) != PagePicture.Kind.PICTURE for row in fresh["pictures"]):
        raise Refused("picture_gone")
    if fresh == content(page):
        return page
    page.draft, page.state, page.reason = fresh, State.DRAFT, ""
    page.version += 1
    page.save()
    _clean(page)
    return page


def _clean(page: PublicPage) -> None:
    """What no version shows any more. Somebody may be choosing pictures now, so not at once."""
    old = timezone.now() - timedelta(days=1)
    unused = PagePicture.objects.of(page.institute).exclude(pk__in=_used(page.draft, page.live))
    unused.filter(created_at__lt=old).delete()


@transaction.atomic
def add_picture(institute: Institute, kind: str, upload: UploadedFile) -> PagePicture:
    side = LOGO_SIDE if kind == PagePicture.Kind.LOGO else PICTURE_SIDE
    drawn, _ = papers.read(upload, longest=side, pdf_max=0)
    institute = _locked(institute)
    if PagePicture.objects.of(institute).count() >= MAX_FILES:
        raise Refused("too_many")
    width, height = Image.open(io.BytesIO(drawn)).size
    return PagePicture.objects.create(
        institute=institute, kind=kind, content=drawn, width=width, height=height
    )


@transaction.atomic
def send(institute: Institute, by: User) -> PublicPage:
    institute = _locked(institute)
    page = page_of(institute)
    if not content(page)["about"]:
        raise Refused("page_empty")
    if page.state == State.WAITING:
        return page
    if page.state == State.LIVE:
        raise Refused("page_unchanged")
    page.state, page.reason, page.sent_at = State.WAITING, "", timezone.now()
    page.save()
    _note(institute, Record.Action.PAGE_SENT, by)
    notify.page_sent(institute)
    return page


# ── The owner looks ──────────────────────────────────────────────────────────────────────────


def _waiting(institute: Institute, version: int) -> PublicPage:
    page = page_of(_locked(institute))
    if page.state != State.WAITING or page.version != version:
        raise Refused("page_changed")  # while the owner was reading
    return page


def _checked(page: PublicPage, owner: User, state: str, reason: str = "") -> None:
    page.state, page.reason = state, reason
    page.checked_by, page.checked_at = owner, timezone.now()
    page.save()


@transaction.atomic
def publish(institute: Institute, owner: User, version: int) -> None:
    page = _waiting(institute, version)
    page.live = content(page)
    _checked(page, owner, State.LIVE)
    _clean(page)
    _note(institute, Record.Action.PAGE_PUBLISHED, owner)
    notify.page_checked(institute, "setu_page_live")


@transaction.atomic
def send_back(institute: Institute, owner: User, version: int, reason: str) -> None:
    if not reason:
        raise Refused("reason_missing")
    page = _waiting(institute, version)
    _checked(page, owner, State.RETURNED, reason)
    _note(institute, Record.Action.PAGE_RETURNED, owner, reason=reason)
    notify.page_checked(institute, "setu_page_returned", reason)
