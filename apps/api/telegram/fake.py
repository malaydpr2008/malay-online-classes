"""A stand-in for Telegram in tests, dev and CI (slice 020 research R13).

Calls are kept in the Django cache, one entry per chat, so the api and worker containers share
them and parallel E2E tests don't mix. `manage.py telegram_fake` reads them.
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.cache import cache

TTL = 3600
BOT_ID = 1
NO_CHAT = 0  # calls that name no chat (setWebhook, setMyCommands…)


def _calls(chat_id: int) -> str:
    return f"telegram-fake:calls:{chat_id}"


def _failures(chat_id: int) -> str:
    return f"telegram-fake:failures:{chat_id}"


def calls(chat_id: int = NO_CHAT) -> list[dict[str, Any]]:
    return list(cache.get(_calls(chat_id)) or [])


def texts(chat_id: int) -> list[str]:
    return [call["params"].get("text", "") for call in calls(chat_id)]


def methods(chat_id: int) -> list[str]:
    return [call["method"] for call in calls(chat_id)]


def fail_next(chat_id: int, *statuses: int, reason: str = "") -> None:
    """The next calls about this chat answer with these HTTP statuses."""
    cache.set(_failures(chat_id), [[status, reason] for status in statuses], TTL)


def set_chat(chat_id: int, **fields: Any) -> None:
    """What Telegram says about a group or channel: `title`, `type`, `members`, `rights`…"""
    key = f"telegram-fake:chat:{chat_id}"
    cache.set(key, {**(cache.get(key) or {}), **fields}, TTL)


def chat(chat_id: int) -> dict[str, Any]:
    return dict(cache.get(f"telegram-fake:chat:{chat_id}") or {})


class FakeTransport:
    def send(
        self,
        method: str,
        params: dict[str, Any],
        timeout: float,
        files: dict[str, tuple[str, bytes]] | None = None,
    ) -> tuple[int, Any]:
        chat_id = int(params.get("chat_id") or NO_CHAT)
        failures = list(cache.get(_failures(chat_id)) or [])
        if failures:
            status, reason = failures.pop(0)
            cache.set(_failures(chat_id), failures, TTL)
            parameters = {"retry_after": 3} if status == 429 else {}
            body = {"ok": False, "error_code": status, "parameters": parameters}
            return status, {**body, "description": reason}
        done = calls(chat_id)
        entry: dict[str, Any] = {"method": method, "params": params}
        if files:
            entry["files"] = {name: file[0] for name, file in files.items()}
        cache.set(_calls(chat_id), [*done, entry], TTL)
        number = len(done) * 10 + 1  # room for an album's messages
        return 200, {"ok": True, "result": self._result(method, params, chat_id, number)}

    def _result(self, method: str, params: dict[str, Any], chat_id: int, number: int) -> Any:
        if method == "getMe":
            return {"id": BOT_ID, "is_bot": True, "username": settings.TELEGRAM_BOT_USERNAME}
        if method == "getWebhookInfo":
            webhooks = [c["params"] for c in calls() if c["method"] == "setWebhook"]
            return {"url": webhooks[-1]["url"] if webhooks else "", "pending_update_count": 0}
        if method in ("sendMessage", "sendPoll"):
            return {"message_id": number}
        if method == "sendPhoto":
            return {"message_id": number, "photo": [{"file_id": "small"}, {"file_id": "photo-0"}]}
        if method == "sendDocument":
            return {"message_id": number, "document": {"file_id": "document-0"}}
        if method == "sendMediaGroup":
            return [
                {"message_id": number + index, "photo": [{"file_id": f"photo-{index}"}]}
                for index in range(len(params["media"]))
            ]
        if method == "createChatInviteLink":
            return {"invite_link": f"https://t.me/+fake{abs(chat_id)}x{number}"}
        if method == "createForumTopic":
            return {"message_thread_id": number, "name": params["name"]}
        return self._chat_result(method, chat_id)

    def _chat_result(self, method: str, chat_id: int) -> Any:
        about = chat(chat_id)
        if method == "getChat":
            return {
                "id": chat_id,
                "type": about.get("type", "supergroup"),
                "title": about.get("title", "Test group"),
                "username": about.get("username", ""),
                "is_forum": about.get("is_forum", False),
            }
        if method == "getChatMemberCount":
            return about.get("members", 12)
        if method == "getChatMember":
            return {"status": "administrator", **dict.fromkeys(about.get("rights", []), True)}
        return True
