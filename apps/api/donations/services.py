"""The rules for donation reports (slice 009, research R8, R9). Views and the admin call these."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from django.db import transaction
from django.utils import timezone

from cms.models import SiteSettings
from engagement.profanity import find_listed

from .models import DonationIntent

# URL-like tokens: a scheme, "www.", or a dotted host with a common TLD (research R8)
LINK = re.compile(
    r"(https?://|www\.|\b[\w-]+\.(com|in|net|org|info|io|co|xyz|online|site|top|link|me)\b)",
    re.IGNORECASE,
)


def clean_text(value: str) -> str:
    """Strip, and drop control and format characters (zero-width spaces and the like)."""
    kept = (char for char in value if unicodedata.category(char) not in ("Cc", "Cf"))
    return "".join(kept).strip()


def needs_review(text: str) -> bool:
    if not text:
        return False
    if LINK.search(text):
        return True
    return bool(find_listed(text, SiteSettings.load().blocked_words))


def create_intent(
    *,
    amount_paise: int | None,
    name: str,
    message: str,
    show_on_wall: bool,
    utm: dict[str, str],
) -> DonationIntent:
    name, message = clean_text(name), clean_text(message)
    return DonationIntent.objects.create(
        amount_paise=amount_paise,
        name=name,
        message=message,
        show_on_wall=show_on_wall,
        utm_source=utm.get("utm_source", ""),
        utm_medium=utm.get("utm_medium", ""),
        utm_campaign=utm.get("utm_campaign", ""),
        flagged=needs_review(f"{name}\n{message}"),
    )


def _locked(intent_id: int) -> DonationIntent:
    return DonationIntent.objects.select_for_update().get(pk=intent_id)


class NotEligibleForWall(Exception):
    """The Donor didn't opt in to the wall or gave no name."""


@transaction.atomic
def verify(intent_id: int, actor: Any, amount_paise: int | None = None) -> DonationIntent:
    """Matched to the bank statement; may correct the amount. Idempotent."""
    intent = _locked(intent_id)
    changed = False
    if intent.verified_at is None:
        intent.verified_at, intent.verified_by = timezone.now(), actor
        changed = True
    if amount_paise is not None and amount_paise != intent.amount_paise:
        intent.amount_paise = amount_paise
        changed = True
    if changed:
        intent.full_clean()
        intent.save()
    return intent


@transaction.atomic
def approve_for_wall(intent_id: int, actor: Any) -> DonationIntent:
    intent = _locked(intent_id)
    if not intent.can_go_on_wall:
        raise NotEligibleForWall(intent_id)
    if intent.wall_approved_at is None:
        intent.wall_approved_at, intent.wall_approved_by = timezone.now(), actor
        intent.save()
    return intent


@transaction.atomic
def remove_from_wall(intent_id: int, actor: Any) -> DonationIntent:
    intent = _locked(intent_id)
    if intent.wall_approved_at is not None:
        intent.wall_approved_at, intent.wall_approved_by = None, None
        intent.save()
    return intent
