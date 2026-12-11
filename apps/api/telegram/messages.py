"""The ways a message leaves (slice 020 research R7).

`to_member` is the only door for a message we start: it checks the member still wants it, here
and again in the worker. `reply` answers something the person just did in the bot, so only
`updates.py` may call it (`tests/test_send.py` checks). `code` sends a code the person asked for a
moment ago on the website, whatever their updates switch says (slice 024 R4).
"""

from __future__ import annotations

from typing import Any

from django.core.cache import cache
from django.db import transaction

from accounts.models import User

from . import access, texts
from .models import JoinRequest, TelegramAccount
from .tasks import send, turn_away

REPLIES_A_MINUTE = 20
REMOVE_KEYBOARD: dict[str, Any] = {"remove_keyboard": True}


def phone_keyboard(language: str) -> dict[str, Any]:
    return {
        "keyboard": [
            [{"text": texts.button("share_phone", language), "request_contact": True}],
            [{"text": texts.button("not_mine", language)}],
        ],
        "resize_keyboard": True,
        "one_time_keyboard": True,
    }


def _too_many(chat_id: int) -> bool:
    key = f"telegram:replies:{chat_id}"
    if cache.add(key, 1, 60):
        return False
    try:
        return int(cache.incr(key)) > REPLIES_A_MINUTE
    except ValueError:  # it expired between the two calls
        return False


def reply(
    chat_id: int, key: str, language: str, markup: dict[str, Any] | None = None, **params: str
) -> None:
    if _too_many(chat_id):
        return
    body = texts.text(key, language, **params)
    transaction.on_commit(lambda: send.delay(chat_id=chat_id, text=body, markup=markup))


def decline_stranger(
    tg_chat_id: int, tg_user_id: int, private_chat_id: int, language: str, url: str
) -> None:
    """Answers someone who isn't registered, then declines them. In this order: Telegram lets us
    write to a stranger only until their request is decided."""
    body = "" if _too_many(tg_user_id) else texts.text("join_register", language, url=url)
    transaction.on_commit(
        lambda: turn_away.delay(
            tg_chat_id=tg_chat_id,
            tg_user_id=tg_user_id,
            private_chat_id=private_chat_id,
            text=body,
        )
    )


def greet(row: JoinRequest) -> None:
    """The answer to a request the bot approved by itself: the person asked a moment ago."""
    account = TelegramAccount.objects.filter(user=row.user).first()
    if account is not None:
        language = row.user.preferred_language
        reply(account.tg_user_id, "join_approved", language, chat=row.chat.title)


def code(user: User, key: str, **params: str) -> bool:
    """False when there is no connection, or they blocked the bot."""
    if not access.reaches(user):
        return False
    account = TelegramAccount.objects.get(user=user)
    if _too_many(account.tg_user_id):
        return False
    body = texts.text(key, user.preferred_language, **params)
    transaction.on_commit(lambda: send.delay(chat_id=account.tg_user_id, text=body))
    return True


def to_member(user: User, key: str, **params: str) -> bool:
    """Queues a message to a member who wants them; False when they don't (FR-013)."""
    account = TelegramAccount.objects.select_related("user").filter(user=user).first()
    if account is None or not account.can_message:
        return False
    body = texts.text(key, user.preferred_language, **params)
    account_id, chat_id = account.pk, account.tg_user_id
    transaction.on_commit(lambda: send.delay(chat_id=chat_id, text=body, account_id=account_id))
    return True
