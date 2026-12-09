"""A thin Telegram Bot API client (slice 020 research R1).

The bot token is part of the request URL, and `requests` puts URLs in its exceptions. So errors
leave this module rebuilt (`from None`) with only the method and what kind of failure it was.
"""

from __future__ import annotations

from typing import Any, Protocol

import requests
from django.conf import settings

BASE_URL = "https://api.telegram.org/bot"
TIMEOUT = 10


class TelegramError(Exception):
    """Base class; the message never holds the token, a chat id, a phone or a text."""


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
    """The network failed or Telegram answered 5xx: worth another try."""


class Transport(Protocol):
    def send(self, method: str, params: dict[str, Any], timeout: float) -> tuple[int, Any]: ...


class LiveTransport:
    def send(self, method: str, params: dict[str, Any], timeout: float) -> tuple[int, Any]:
        url = f"{BASE_URL}{settings.TELEGRAM_BOT_TOKEN}/{method}"
        try:
            response = requests.post(url, json=params, timeout=timeout)
        except requests.RequestException as error:
            raise Outage(f"{method}: {type(error).__name__}") from None
        try:
            return response.status_code, response.json()
        except ValueError:
            return response.status_code, {}


def transport() -> Transport:
    if settings.TELEGRAM_FAKE:
        from .fake import FakeTransport

        return FakeTransport()
    return LiveTransport()


def call(method: str, *, timeout: float = TIMEOUT, **params: Any) -> Any:
    """Calls one Bot API method and returns its `result`."""
    status, body = transport().send(method, params, timeout)
    body = body if isinstance(body, dict) else {}
    if status == 200 and body.get("ok"):
        return body.get("result")
    if status == 403:
        raise Blocked(f"{method}: blocked")
    if status == 429:
        raise RetryAfter(method, int((body.get("parameters") or {}).get("retry_after") or 1))
    if 400 <= status < 500:
        raise Refused(method, status)
    raise Outage(f"{method}: answered {status}")
