"""The rules of a connection: connect, verify the phone, updates on/off, disconnect (slice 020)."""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from accounts.models import ConsentRecord, User, e164_validator

from . import answers
from .models import HandledUpdate, JoinRequest, LinkCode, Membership, TelegramAccount
from .texts import CONSENT_VERSION

CODE_TTL = timedelta(minutes=15)
Outcome = HandledUpdate.Outcome
Source = ConsentRecord.Source


@dataclass(frozen=True)
class Person:
    """Who sent an update, as Telegram says."""

    id: int
    first_name: str
    username: str
    language: str


def _digest(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()


def record_consent(user: User, action: str, source: str, version: str = CONSENT_VERSION) -> None:
    ConsentRecord.objects.create(
        user=user,
        purpose=ConsentRecord.Purpose.TELEGRAM_UPDATES,
        action=action,
        text_version=version,
        terms_version=settings.LEGAL_TERMS_VERSION,
        privacy_version=settings.LEGAL_PRIVACY_VERSION,
        source=source,
    )


def new_link(user: User) -> tuple[str, datetime]:
    """A fresh one-time link; any earlier one stops working. The caller checked the consent."""
    code = secrets.token_urlsafe(32)  # 43 characters of A-Za-z0-9_-; Telegram allows 64
    now = timezone.now()
    expires_at = now + CODE_TTL
    LinkCode.objects.update_or_create(
        user=user,
        defaults={
            "code_hash": _digest(code),
            "consent_text_version": CONSENT_VERSION,
            "created_at": now,
            "expires_at": expires_at,
        },
    )
    return f"https://t.me/{settings.TELEGRAM_BOT_USERNAME}?start={code}", expires_at


@transaction.atomic
def connect(code: str, person: Person) -> tuple[str, TelegramAccount | None]:
    found = (
        LinkCode.objects.select_for_update(of=("self",))
        .select_related("user")
        .filter(code_hash=_digest(code), expires_at__gt=timezone.now(), user__is_active=True)
        .first()
    )
    if found is None:
        return Outcome.EXPIRED, None
    user = found.user
    if TelegramAccount.objects.filter(tg_user_id=person.id).exclude(user=user).exists():
        return Outcome.TAKEN, None  # the code stays good for after /disconnect
    try:
        with transaction.atomic():
            account = TelegramAccount.objects.create(
                user=user,
                tg_user_id=person.id,
                first_name=person.first_name,
                username=person.username,
            )
    except IntegrityError:  # two Starts at the same moment
        return Outcome.TAKEN, None
    record_consent(
        user, ConsentRecord.Action.GIVEN, Source.TELEGRAM, version=found.consent_text_version
    )
    found.delete()
    answers.adopt(account)  # what they tapped under events before (slice 022)
    return Outcome.OK, account


def _number_of(contact: dict[str, Any]) -> str:
    digits = "".join(c for c in str(contact.get("phone_number") or "") if c in "0123456789")
    return f"+{digits}"  # Telegram sends it with or without the plus


@transaction.atomic
def verify_phone(account: TelegramAccount, contact: dict[str, Any], person: Person) -> str:
    """The text key to answer with. A number that doesn't match is compared and dropped."""
    if contact.get("user_id") != person.id:
        return "own_number_only"
    user = User.objects.select_for_update().get(pk=account.user_id)
    number = _number_of(contact)
    if user.phone and user.phone != number:
        account.phone_mismatch_at = timezone.now()
        account.save(update_fields=["phone_mismatch_at"])
        return "phone_mismatch"
    answer = "phone_verified"
    fields = ["verified_phone", "phone_verified_at"]
    if not user.phone:
        try:
            e164_validator(number)
        except ValidationError:
            return "own_number_only"
        user.phone = number
        fields.append("phone")
        answer = "phone_saved"
    user.verified_phone = number
    user.phone_verified_at = timezone.now()
    user.save(update_fields=fields)
    if account.phone_mismatch_at is not None:
        account.phone_mismatch_at = None
        account.save(update_fields=["phone_mismatch_at"])
    return answer


@transaction.atomic
def set_updates(account: TelegramAccount, on: bool, source: str) -> None:
    """Turns updates on or off; a change writes a consent row, a repeat does not."""
    account = (
        TelegramAccount.objects.select_for_update(of=("self",))
        .select_related("user")
        .get(pk=account.pk)
    )
    if on == (account.updates_off_at is None):
        return
    account.updates_off_at = None if on else timezone.now()
    account.save(update_fields=["updates_off_at"])
    action = ConsentRecord.Action.GIVEN if on else ConsentRecord.Action.WITHDRAWN
    record_consent(account.user, action, source)


@transaction.atomic
def disconnect(account: TelegramAccount, source: str) -> None:
    """Forgets the Telegram account, its groups (021 FR-021), answers and messages (022,
    `privacy.forget`). A verified phone stays verified."""
    Membership.objects.filter(user=account.user).delete()
    JoinRequest.objects.filter(user=account.user).delete()
    if account.updates_off_at is None:
        record_consent(account.user, ConsentRecord.Action.WITHDRAWN, source)
    account.delete()
