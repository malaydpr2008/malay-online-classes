"""Sending and tidying (contracts/bot.md § Sending). Logs never hold a chat id, name or text."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from celery import shared_task
from django.utils import timezone

from . import client
from .models import HandledUpdate, LinkCode, TelegramAccount

logger = logging.getLogger(__name__)

RETRY_DELAYS = (5, 20, 60)  # after a network failure or a 5xx
MAX_WAITS = 5  # times Telegram may ask us to slow down
KEEP_UPDATES = timedelta(days=7)


@shared_task(bind=True, name="telegram.send", max_retries=None, ignore_result=True)
def send(
    self: Any,
    *,
    chat_id: int,
    text: str,
    markup: dict[str, Any] | None = None,
    account_id: int | None = None,
    failures: int = 0,
    waits: int = 0,
) -> None:
    """Sends one message. With `account_id` it is one we started, so the member's choice is read
    again now: they may have stopped, blocked us or left since it was queued."""
    if account_id is not None:
        account = (
            TelegramAccount.objects.select_related("user")
            .filter(pk=account_id, tg_user_id=chat_id)
            .first()
        )
        if account is None or not account.can_message:
            return
    params: dict[str, Any] = {"chat_id": chat_id, "text": text}
    if markup is not None:
        params["reply_markup"] = markup
    again = {"chat_id": chat_id, "text": text, "markup": markup, "account_id": account_id}
    try:
        client.call("sendMessage", **params)
    except client.Blocked:
        TelegramAccount.objects.filter(tg_user_id=chat_id, blocked_at=None).update(
            blocked_at=timezone.now()
        )
    except client.RetryAfter as error:
        if waits >= MAX_WAITS:
            logger.error("telegram gave up: %s", error)
            return
        raise self.retry(
            kwargs={**again, "failures": failures, "waits": waits + 1}, countdown=error.seconds
        ) from None
    except client.Outage as error:
        if failures >= len(RETRY_DELAYS):
            logger.error("telegram gave up after %d tries: %s", failures + 1, error)
            return
        raise self.retry(
            kwargs={**again, "failures": failures + 1, "waits": waits},
            countdown=RETRY_DELAYS[failures],
        ) from None
    except client.Refused as error:
        logger.error("telegram refused a message: %s", error)


@shared_task(name="telegram.purge", ignore_result=True)
def purge() -> int:
    now = timezone.now()
    codes, _ = LinkCode.objects.filter(expires_at__lte=now).delete()
    updates, _ = HandledUpdate.objects.filter(created_at__lte=now - KEEP_UPDATES).delete()
    return codes + updates
