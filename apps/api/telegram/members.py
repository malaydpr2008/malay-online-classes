"""Connected members in our chats: who is in, mute, remove, allow back (slice 021 US4).

Telegram never lists a group's members, so people we don't know are not here (research R9).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from django.utils import timezone

from . import client
from .models import Chat, HandledUpdate, Membership, TelegramAccount

Kind = HandledUpdate.Kind
Outcome = HandledUpdate.Outcome
State = Membership.State

MUTES = {"1h": timedelta(hours=1), "1d": timedelta(days=1), "1w": timedelta(weeks=1)}
FOR_GOOD = datetime(9999, 1, 1, tzinfo=UTC)
TALK = (
    "can_send_messages", "can_send_audios", "can_send_documents", "can_send_photos",
    "can_send_videos", "can_send_video_notes", "can_send_voice_notes", "can_send_polls",
    "can_send_other_messages", "can_add_web_page_previews", "can_change_info",
    "can_invite_users", "can_pin_messages", "can_manage_topics",
)  # fmt: skip


def followed(change: dict[str, Any]) -> tuple[str, str]:
    """`chat_member`: somebody came, left, was limited or removed, in Telegram or by us."""
    new = change.get("new_chat_member") or {}
    chat = Chat.objects.in_use().filter(tg_chat_id=change["chat"]["id"]).first()
    account = TelegramAccount.objects.filter(
        tg_user_id=(new.get("user") or {}).get("id") or 0
    ).first()
    if chat is None or account is None:
        return Kind.IGNORED, Outcome.OK
    status = new.get("status")
    here = status in ("creator", "administrator", "member") or (
        status == "restricted" and bool(new.get("is_member"))
    )
    muted = None
    if status == "restricted" and not new.get("can_send_messages"):
        until = int(new.get("until_date") or 0)
        muted = datetime.fromtimestamp(until, tz=UTC) if until else FOR_GOOD
    state = State.IN if here else State.REMOVED if status == "kicked" else State.LEFT
    row = Membership.objects.filter(chat=chat, user_id=account.user_id).first()
    if row is None:
        if not here:
            return Kind.MEMBER, Outcome.OK  # never seen in, and now out
        row = Membership(chat=chat, user_id=account.user_id)
    if here and (row.joined_at is None or row.state != State.IN):
        row.joined_at = timezone.now()
    row.state, row.muted_until, row.changed_at = state, muted, timezone.now()
    row.save()
    return Kind.MEMBER, Outcome.OK


def _ask(row: Membership, method: str, **params: Any) -> None:
    account = TelegramAccount.objects.get(user_id=row.user_id)
    client.call(method, chat_id=row.chat.tg_chat_id, user_id=account.tg_user_id, **params)


def _saved(row: Membership, **changes: Any) -> None:
    for name, value in {**changes, "changed_at": timezone.now()}.items():
        setattr(row, name, value)
    row.save(update_fields=[*changes, "changed_at"])


def mute(row: Membership, length: timedelta) -> None:
    until = timezone.now() + length
    _ask(
        row,
        "restrictChatMember",
        permissions=dict.fromkeys(TALK, False),
        until_date=int(until.timestamp()),
    )
    _saved(row, muted_until=until)


def unmute(row: Membership) -> None:
    _ask(row, "restrictChatMember", permissions=dict.fromkeys(TALK, True))
    _saved(row, muted_until=None)


def remove(row: Membership) -> None:
    _ask(row, "banChatMember")
    _saved(row, state=State.REMOVED, muted_until=None)


def allow_back(row: Membership) -> None:
    """They may use the link again; nobody is put back in."""
    _ask(row, "unbanChatMember", only_if_banned=True)
    _saved(row, state=State.LEFT)
