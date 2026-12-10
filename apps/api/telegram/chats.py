"""Groups and channels the bot is in (slice 021 US2, contracts/bot.md).

Telegram tells us when the bot is added, promoted or removed. Only staff with `run_telegram` can
bring it in (research R1); changes to a chat we know are followed whoever makes them.
"""

from __future__ import annotations

import contextlib
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

from accounts.models import User

from . import client
from .models import RUN_TELEGRAM, Chat, HandledUpdate, TelegramAccount, Topic

Kind = HandledUpdate.Kind
Outcome = HandledUpdate.Outcome
Result = tuple[str, str]

GROUP_RIGHTS: dict[str, str] = {
    "can_invite_users": "make join links and let people in",
    "can_restrict_members": "mute and remove members",
    "can_delete_messages": "delete posts older than 2 days",
    "can_pin_messages": "pin posts",
}
TOPIC_RIGHTS: dict[str, str] = {"can_manage_topics": "make topics"}
CHANNEL_RIGHTS: dict[str, str] = {
    "can_post_messages": "post",
    "can_edit_messages": "correct and pin posts",
    "can_delete_messages": "delete posts older than 2 days",
    "can_invite_users": "make join links and let people in",
    "can_restrict_members": "remove members",
}
# Group messages carry what people write; only these parts of a message concern us (research R2)
TOPIC_EVENTS = (
    "forum_topic_created",
    "forum_topic_edited",
    "forum_topic_closed",
    "forum_topic_reopened",
)
SERVICE = (*TOPIC_EVENTS, "new_chat_title", "migrate_to_chat_id")
TOPIC_SEEN = 24 * 3600
LEAVE_AFTER = 5


def needed_rights(chat: Chat) -> dict[str, str]:
    if chat.is_channel:
        return CHANNEL_RIGHTS
    return {**GROUP_RIGHTS, **(TOPIC_RIGHTS if chat.is_forum else {})}


def missing_rights(chat: Chat) -> list[str]:
    """What the bot can't do here, in plain words."""
    return [words for right, words in needed_rights(chat).items() if not chat.can(right)]


def can_post(chat: Chat) -> bool:
    return chat.removed_at is None and (not chat.is_channel or chat.can("can_post_messages"))


def add_links() -> dict[str, str]:
    """Telegram's own picker, with the rights already chosen (research R10)."""
    bot = f"https://t.me/{settings.TELEGRAM_BOT_USERNAME}"

    def admin(rights: dict[str, str]) -> str:
        return "+".join(right.removeprefix("can_") for right in rights)

    return {
        "group": f"{bot}?startgroup=add&admin={admin({**GROUP_RIGHTS, **TOPIC_RIGHTS})}",
        "channel": f"{bot}?startchannel&admin={admin(CHANNEL_RIGHTS)}",
    }


def _rights(member: dict[str, Any]) -> list[str]:
    return sorted(key for key, value in member.items() if key.startswith("can_") and value is True)


def _staff(tg_user_id: Any) -> User | None:
    account = (
        TelegramAccount.objects.select_related("user").filter(tg_user_id=tg_user_id or 0).first()
    )
    if account is None or not account.user.is_active or not account.user.has_perm(RUN_TELEGRAM):
        return None
    return account.user


def bot_changed(change: dict[str, Any]) -> Result:
    """`my_chat_member` in a group or channel: the bot was added, promoted, limited or removed."""
    from .tasks import leave_chat, refresh_chat

    about, bot = change["chat"], change.get("new_chat_member") or {}
    status = bot.get("status")
    gone = status in ("left", "kicked") or (status == "restricted" and not bot.get("is_member"))
    chat = Chat.objects.select_for_update().filter(tg_chat_id=about["id"]).first()
    if gone:
        if chat is None or chat.removed_at is not None:
            return Kind.IGNORED, Outcome.OK
        mark_removed(chat)
        return Kind.CHAT, Outcome.LEFT_CHAT
    if chat is None or chat.removed_at is not None:
        adder = _staff((change.get("from") or {}).get("id"))
        if adder is None:
            tg_chat_id = int(about["id"])
            # a little later, and only if it is still unknown: a group that just became a
            # supergroup may announce its new number before the old one says so
            transaction.on_commit(
                lambda: leave_chat.apply_async((tg_chat_id,), countdown=LEAVE_AFTER)
            )
            return Kind.CHAT, Outcome.STRANGER
        chat = chat or Chat(tg_chat_id=about["id"])
        chat.added_by, chat.removed_at = adder, None
    _describe(chat, about)
    chat.rights = _rights(bot)
    chat.save()
    chat_pk = chat.pk
    transaction.on_commit(lambda: refresh_chat.delay(chat_pk))
    return Kind.CHAT, Outcome.OK


def _describe(chat: Chat, about: dict[str, Any]) -> None:
    chat.kind = about.get("type") or chat.kind
    chat.title = str(about.get("title") or chat.title or "Untitled")[:255]
    chat.username = str(about.get("username") or "")[:64]
    chat.is_forum = bool(about.get("is_forum"))


def mark_removed(chat: Chat) -> None:
    """The bot is out: its links are dead and posts no longer offer the chat."""
    chat.removed_at = timezone.now()
    chat.rights, chat.invite_link, chat.join_mode = [], "", Chat.JoinMode.OFF
    chat.save(update_fields=["removed_at", "rights", "invite_link", "join_mode"])


def refresh(chat: Chat) -> bool:
    """Asks Telegram how things are; False when it can't be reached."""
    bot_id = int(settings.TELEGRAM_BOT_TOKEN.partition(":")[0])
    try:
        about = client.call("getChat", chat_id=chat.tg_chat_id) or {}
        bot = client.call("getChatMember", chat_id=chat.tg_chat_id, user_id=bot_id) or {}
        count = client.call("getChatMemberCount", chat_id=chat.tg_chat_id)
    except (client.Refused, client.Blocked):
        mark_removed(chat)
        return True
    except client.TelegramError:
        return False
    _describe(chat, about)
    chat.rights, chat.member_count, chat.checked_at = _rights(bot), int(count), timezone.now()
    chat.save(
        update_fields=[
            "kind", "title", "username", "is_forum", "rights", "member_count", "checked_at",
        ]
    )  # fmt: skip
    return True


# ── Messages in groups: only the parts about the group itself ────────────────────────────────


def concerns_us(message: dict[str, Any]) -> bool:
    """False for everything people write: such an update is dropped before the database."""
    if any(key in message for key in SERVICE):
        return True
    # a topic older than the bot shows its name in the message it starts with
    start = message.get("reply_to_message") or {}
    if message.get("is_topic_message") and "forum_topic_created" in start:
        key = f"telegram:topic:{message['chat']['id']}:{message.get('message_thread_id')}"
        return bool(cache.add(key, 1, TOPIC_SEEN))
    return False


def group_event(message: dict[str, Any]) -> Result:
    chat = Chat.objects.select_for_update().filter(tg_chat_id=message["chat"]["id"]).first()
    if chat is None or chat.removed_at is not None:
        return Kind.IGNORED, Outcome.OK
    if "migrate_to_chat_id" in message:
        _move(chat, int(message["migrate_to_chat_id"]))
        return Kind.CHAT, Outcome.OK
    if "new_chat_title" in message:
        chat.title = str(message["new_chat_title"])[:255]
        chat.save(update_fields=["title"])
        return Kind.CHAT, Outcome.OK
    _topic(chat, message)
    return Kind.TOPIC, Outcome.OK


def _move(chat: Chat, tg_chat_id: int) -> None:
    """Telegram made the group a supergroup: a new number, the same chat for us."""
    from .tasks import refresh_chat

    Chat.objects.filter(tg_chat_id=tg_chat_id).exclude(pk=chat.pk).delete()
    chat.tg_chat_id, chat.kind = tg_chat_id, Chat.Kind.SUPERGROUP
    chat.save(update_fields=["tg_chat_id", "kind"])
    transaction.on_commit(lambda: refresh_chat.delay(chat.pk))


def _topic(chat: Chat, message: dict[str, Any]) -> None:
    thread_id = message.get("message_thread_id")
    if not thread_id:
        return
    start = (message.get("reply_to_message") or {}).get("forum_topic_created")
    named = message.get("forum_topic_created") or message.get("forum_topic_edited") or start or {}
    changes: dict[str, Any] = {}
    if named.get("name"):
        changes["name"] = str(named["name"])[:128]
    if "forum_topic_closed" in message or "forum_topic_reopened" in message:
        changes["closed"] = "forum_topic_closed" in message
    if "name" in changes:
        Topic.objects.update_or_create(chat=chat, thread_id=thread_id, defaults=changes)
    elif changes:
        Topic.objects.filter(chat=chat, thread_id=thread_id).update(**changes)


# ── What staff do on the chat's page. Telegram is asked at once, so the answer is on the page ───


def set_joining(chat: Chat, mode: str) -> None:
    """One way in at a time; the link before it stops working (FR-009). May raise TelegramError."""
    if chat.invite_link:
        try:
            client.call(
                "revokeChatInviteLink", chat_id=chat.tg_chat_id, invite_link=chat.invite_link
            )
        except client.Refused as error:
            if "rights" in error.reason.lower():
                raise  # the old link still works, so don't say it stopped
        chat.invite_link, chat.join_mode = "", Chat.JoinMode.OFF
        chat.save(update_fields=["invite_link", "join_mode"])
    if mode != Chat.JoinMode.OFF:
        asks: dict[str, Any] = (
            {"creates_join_request": True} if mode == Chat.JoinMode.APPROVAL else {}
        )
        made = client.call("createChatInviteLink", chat_id=chat.tg_chat_id, name="Website", **asks)
        chat.invite_link = str(made["invite_link"])
    chat.join_mode = mode
    chat.save(update_fields=["invite_link", "join_mode"])


def make_topic(chat: Chat, name: str) -> Topic:
    made = client.call("createForumTopic", chat_id=chat.tg_chat_id, name=name)
    # Telegram's own notice of it may come first
    topic, _ = Topic.objects.update_or_create(
        chat=chat, thread_id=int(made["message_thread_id"]), defaults={"name": name}
    )
    return topic


def leave(chat: Chat) -> None:
    with contextlib.suppress(client.Refused, client.Blocked):  # already out
        client.call("leaveChat", chat_id=chat.tg_chat_id)
    mark_removed(chat)
