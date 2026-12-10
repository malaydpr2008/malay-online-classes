"""The Telegram part of a member's data export (slice 020 FR-016), and forgetting it."""

from __future__ import annotations

from typing import Any

from accounts.models import User

from .models import EventAnswer, JoinRequest, MemberDelivery, Membership, TelegramAccount


def forget(sender: Any, instance: TelegramAccount, **kwargs: Any) -> None:
    """`pre_delete` of a connection: the member disconnected, or the account is being deleted.
    Their answers to events and the record of messages go; the events' numbers follow (022
    FR-021)."""
    from . import answers

    mine = EventAnswer.objects.filter(user_id=instance.user_id)
    events = list(mine.values_list("event_id", flat=True))
    mine.delete()
    MemberDelivery.objects.filter(user_id=instance.user_id).delete()
    for event_pk in events:
        answers.queue_refresh(event_pk)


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
        # slice 022 (format_version 8)
        "events": [
            {
                "title": row.event.title,
                "starts_at": row.event.starts_at.isoformat(),
                "answer": row.answer,
                "changed_at": row.changed_at.isoformat(),
            }
            for row in EventAnswer.objects.filter(user=user).select_related("event")
        ],
        "messages": [
            {"status": row.status, "sent_at": row.sent_at.isoformat()}
            for row in MemberDelivery.objects.filter(user=user)
            if row.sent_at
        ],
    }
