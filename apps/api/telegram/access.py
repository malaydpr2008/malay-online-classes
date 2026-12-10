"""Is there a bot, and who may connect to it (slice 020 research R8, R10)."""

from __future__ import annotations

import hashlib
import hmac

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


def available_to(user: User) -> bool:
    """May this member connect? Staff only until an Admin opens it to all (FR-003)."""
    return configured() and (user.is_staff or bool(TelegramSettings.load().open_to_members))


def shown_to(user: User) -> bool:
    """A connected member keeps the page, to stop or disconnect, even if the switch goes off."""
    if not configured():
        return False
    return available_to(user) or TelegramAccount.objects.filter(user=user).exists()
