"""The Telegram part of a member's data export (slice 020 FR-016)."""

from __future__ import annotations

from typing import Any

from accounts.models import User

from .models import JoinRequest, Membership, TelegramAccount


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
        # slice 021 (format_version 7)
        "groups": [
            {
                "title": row.chat.title,
                "state": row.state,
                "joined_at": row.joined_at.isoformat() if row.joined_at else None,
            }
            for row in Membership.objects.filter(user=user).select_related("chat")
        ],
        "join_requests": [
            {
                "title": row.chat.title,
                "state": row.state,
                "created_at": row.created_at.isoformat(),
            }
            for row in JoinRequest.objects.filter(user=user).select_related("chat")
        ],
    }
