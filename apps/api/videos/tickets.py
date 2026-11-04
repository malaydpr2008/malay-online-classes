"""Signed upload tickets (research R2): tusd stays stateless about Django sessions.

The admin upload page asks the API for a ticket (staff + 2FA + add permission) and sends it in the
tus metadata; tusd's pre-create hook checks it before any byte is stored.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePath

from django.conf import settings
from django.core import signing

SALT = "videos.upload"


class InvalidTicket(Exception):
    pass


@dataclass(frozen=True)
class Ticket:
    user_id: int
    max_bytes: int
    asset_id: int | None  # "Replace with upload" onto an existing asset (FR-012a)


def issue(*, user_id: int, max_bytes: int, asset_id: int | None = None) -> str:
    return signing.dumps({"u": user_id, "m": max_bytes, "a": asset_id}, salt=SALT, compress=True)


def read(token: str) -> Ticket:
    try:
        data = signing.loads(token, salt=SALT, max_age=settings.VIDEO_UPLOAD_TTL_SECONDS)
    except signing.BadSignature as exc:  # includes SignatureExpired
        raise InvalidTicket(str(exc)) from exc
    return Ticket(user_id=int(data["u"]), max_bytes=int(data["m"]), asset_id=data.get("a"))


def extension_allowed(filename: str) -> bool:
    return PurePath(filename).suffix.lower().lstrip(".") in settings.VIDEO_EXTENSIONS


def type_allowed(content_type: str) -> bool:
    """Browsers report MKV/MOV inconsistently (or not at all), so only reject clear non-videos."""
    return not content_type or content_type.startswith("video/")
