"""The Telegram part of a member's data export (slice 020 FR-016)."""

from __future__ import annotations

from typing import Any

from accounts.models import User

from .models import TelegramAccount


def export_section(user: User) -> dict[str, Any] | None:
    account = TelegramAccount.objects.filter(user=user).first()
    if account is None:
        return None
    off, blocked = account.updates_off_at, account.blocked_at
    return {
        "tg_user_id": account.tg_user_id,
        "first_name": account.first_name,
        "username": account.username,
        "linked_at": account.linked_at.isoformat(),
        "updates_off_at": off.isoformat() if off else None,
        "blocked_at": blocked.isoformat() if blocked else None,
    }
