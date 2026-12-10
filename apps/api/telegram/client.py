"""A thin Telegram Bot API client (slice 020 research R1).

The bot token is part of the request URL, and `requests` puts URLs in its exceptions. So errors
leave this module rebuilt (`from None`) with only the method and what kind of failure it was.
"""

from __future__ import annotations

import json
from typing import Any, Protocol

import requests
from django.conf import settings
from urllib3.exceptions import NewConnectionError

BASE_URL = "https://api.telegram.org/bot"
TIMEOUT = 10
UPLOAD_TIMEOUT = 120

# field name → (file name, content)
Files = dict[str, tuple[str, bytes]]


class TelegramError(Exception):
    """Base class; the message never holds the token, a chat id, a phone or a text.

    `reason` is Telegram's own description of a refusal. It is for staff screens
    (`reasons.plain`) and stays out of the message, so it is never logged.
    """

    reason = ""


class Blocked(TelegramError):
    """403: the person blocked the bot (or never started it)."""


class RetryAfter(TelegramError):
    """429: wait `seconds` before trying again."""

    def __init__(self, method: str, seconds: int) -> None:
        super().__init__(f"{method}: asked to wait {seconds} s")
        self.seconds = seconds


class Refused(TelegramError):
    """Any other 4xx: a retry would fail the same way."""

    def __init__(self, method: str, code: int) -> None:
        super().__init__(f"{method}: refused with {code}")
        self.code = code


class Outage(TelegramError):
    """The network failed or Telegram answered 5xx: worth another try.

    `maybe_done`: the request left but no answer came, so Telegram may have done it. Repeating a
    post then could show it twice (slice 021 research R6)."""

    def __init__(self, message: str, *, maybe_done: bool = False) -> None:
        super().__init__(message)
        self.maybe_done = maybe_done


class Transport(Protocol):
    def send(
        self, method: str, params: dict[str, Any], timeout: float, files: Files | None = None
    ) -> tuple[int, Any]: ...


def _never_left(error: requests.RequestException) -> bool:
    """No connection was made, so Telegram can't have seen the request."""
    if isinstance(error, requests.ConnectTimeout):
        return True
    cause = getattr(error.args[0] if error.args else None, "reason", None)
    return isinstance(cause, NewConnectionError)


def _form(params: dict[str, Any]) -> dict[str, str]:
    """Multipart fields are text: Telegram takes everything that isn't a string as JSON."""
    return {
        key: value if isinstance(value, str) else json.dumps(value) for key, value in params.items()
    }


class LiveTransport:
    def send(
        self, method: str, params: dict[str, Any], timeout: float, files: Files | None = None
    ) -> tuple[int, Any]:
        url = f"{BASE_URL}{settings.TELEGRAM_BOT_TOKEN}/{method}"
        try:
            if files:
                response = requests.post(url, data=_form(params), files=files, timeout=timeout)
            else:
                response = requests.post(url, json=params, timeout=timeout)
        except requests.RequestException as error:
            raise Outage(
                f"{method}: {type(error).__name__}", maybe_done=not _never_left(error)
            ) from None
        try:
            return response.status_code, response.json()
        except ValueError:
            return response.status_code, {}


def transport() -> Transport:
    if settings.TELEGRAM_FAKE:
        from .fake import FakeTransport

        return FakeTransport()
    return LiveTransport()


def call(
    method: str, *, timeout: float = TIMEOUT, files: Files | None = None, **params: Any
) -> Any:
    """Calls one Bot API method and returns its `result`."""
    if files:
        timeout = max(timeout, UPLOAD_TIMEOUT)
    status, body = transport().send(method, params, timeout, files)
    body = body if isinstance(body, dict) else {}
    if status == 200 and body.get("ok"):
        return body.get("result")
    if status == 429:
        raise RetryAfter(method, int((body.get("parameters") or {}).get("retry_after") or 1))
    if 400 <= status < 500:
        error = Blocked(f"{method}: blocked") if status == 403 else Refused(method, status)
        error.reason = str(body.get("description") or "")
        raise error
    raise Outage(f"{method}: answered {status}")
