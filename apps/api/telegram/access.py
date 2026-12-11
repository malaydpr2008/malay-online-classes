"""Is there a bot, and who may connect to it (slice 020 research R8, R10)."""

from __future__ import annotations

import hashlib
import hmac
from collections.abc import Callable

from django.conf import settings

from accounts.models import User

from .models import TelegramAccount, TelegramSettings


def configured() -> bool:
    return bool(settings.TELEGRAM_BOT_TOKEN)


def webhook_secret() -> str:
    """What Telegram must send with every update. Derived, so production keeps one secret."""
    if settings.TELEGRAM_WEBHOOK_SECRET:
        return str(settings.TELEGRAM_WEBHOOK_SECRET)
    return hmac.new(
        settings.SECRET_KEY.encode(),
        f"telegram-webhook:{settings.TELEGRAM_BOT_TOKEN}".encode(),
        hashlib.sha256,
    ).hexdigest()


_also_for: list[Callable[[User], bool]] = []


def also_for(rule: Callable[[User], bool]) -> None:
    """An app names more people who may connect, whatever the switch says (slice 024 R5)."""
    _also_for.append(rule)


def available_to(user: User) -> bool:
    """May this member connect? Staff only until an Admin opens it to all (FR-003)."""
    if not configured():
        return False
    if user.is_staff or TelegramSettings.load().open_to_members:
        return True
    return any(rule(user) for rule in _also_for)


def reaches(user: User) -> bool:
    """Connected, and the bot isn't blocked: something they ask for will arrive."""
    return (
        configured() and TelegramAccount.objects.filter(user=user, blocked_at__isnull=True).exists()
    )


def shown_to(user: User) -> bool:
    """A connected member keeps the page, to stop or disconnect, even if the switch goes off."""
    if not configured():
        return False
    return available_to(user) or TelegramAccount.objects.filter(user=user).exists()
