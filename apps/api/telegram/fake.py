"""A stand-in for Telegram in tests, dev and CI (slice 020 research R13).

Calls are kept in the Django cache, one entry per chat, so the api and worker containers share
them and parallel E2E tests don't mix. `manage.py telegram_fake` reads them.
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.cache import cache

TTL = 3600
NO_CHAT = 0  # calls that name no chat (setWebhook, setMyCommands…)


def _calls(chat_id: int) -> str:
    return f"telegram-fake:calls:{chat_id}"


def _failures(chat_id: int) -> str:
    return f"telegram-fake:failures:{chat_id}"


def calls(chat_id: int = NO_CHAT) -> list[dict[str, Any]]:
    return list(cache.get(_calls(chat_id)) or [])


def texts(chat_id: int) -> list[str]:
    return [call["params"].get("text", "") for call in calls(chat_id)]


def fail_next(chat_id: int, *statuses: int) -> None:
    """The next calls about this chat answer with these HTTP statuses."""
    cache.set(_failures(chat_id), list(statuses), TTL)


class FakeTransport:
    def send(self, method: str, params: dict[str, Any], timeout: float) -> tuple[int, Any]:
        chat_id = int(params.get("chat_id") or NO_CHAT)
        failures = list(cache.get(_failures(chat_id)) or [])
        if failures:
            status = failures.pop(0)
            cache.set(_failures(chat_id), failures, TTL)
            parameters = {"retry_after": 3} if status == 429 else {}
            return status, {"ok": False, "error_code": status, "parameters": parameters}
        cache.set(_calls(chat_id), [*calls(chat_id), {"method": method, "params": params}], TTL)
        return 200, {"ok": True, "result": self._result(method)}

    def _result(self, method: str) -> Any:
        if method == "getMe":
            return {"id": 1, "is_bot": True, "username": settings.TELEGRAM_BOT_USERNAME}
        if method == "getWebhookInfo":
            webhooks = [c["params"] for c in calls() if c["method"] == "setWebhook"]
            return {"url": webhooks[-1]["url"] if webhooks else "", "pending_update_count": 0}
        if method == "sendMessage":
            return {"message_id": 1}
        return True
