"""A head's second step: a code from our Telegram bot, once a week on each device (research R3).

"Device" is the browser's session, so signing out ends it. `send` is the one place that knows how a
code travels; an SMS provider would stand beside Telegram here.
"""

from __future__ import annotations

import secrets
from datetime import timedelta
from typing import Any, Literal

from django.db import transaction
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac

from accounts.models import User
from accounts.policy import session_used_mfa
from telegram import messages

from .models import StepCode

CODE_TTL = timedelta(minutes=10)
LASTS = timedelta(days=7)
MAX_TRIES = 5
SESSION_KEY = "setu_step"

Result = Literal["ok", "wrong", "expired"]


def _digest(user: User, code: str) -> str:
    return salted_hmac("setu.step", f"{user.pk}:{code}", algorithm="sha256").hexdigest()


@transaction.atomic
def send(user: User) -> bool:
    """A new code; an earlier one stops working. False when Telegram can't reach the person."""
    code = f"{secrets.randbelow(1_000_000):06d}"
    if not messages.code(user, "setu_code", code=code):
        return False
    StepCode.objects.update_or_create(
        user=user,
        defaults={
            "digest": _digest(user, code),
            "expires_at": timezone.now() + CODE_TTL,
            "tries": 0,
        },
    )
    return True


@transaction.atomic
def check(user: User, typed: str) -> Result:
    row = StepCode.objects.select_for_update().filter(user=user).first()
    if row is None or row.expires_at <= timezone.now() or row.tries >= MAX_TRIES:
        return "expired"
    if not constant_time_compare(row.digest, _digest(user, typed)):
        row.tries += 1
        row.save(update_fields=["tries"])
        return "wrong" if row.tries < MAX_TRIES else "expired"
    row.delete()
    return "ok"


def remember(request: Any) -> None:
    until = timezone.now() + LASTS
    request.session[SESSION_KEY] = {"user": request.user.pk, "until": until.timestamp()}


def passed(request: Any) -> bool:
    """A code typed on this device this week, or our staff's two-step sign-in in this session."""
    kept = request.session.get(SESSION_KEY) or {}
    if kept.get("user") == request.user.pk and kept["until"] > timezone.now().timestamp():
        return True
    return session_used_mfa(request)
