from __future__ import annotations

import itertools
from typing import Any

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client
from rest_framework.test import APIClient

from telegram import updates
from telegram.models import TelegramAccount, TelegramSettings

PHONE = "+919876543210"
CHAT = 700_001
WEBHOOK = "/api/v1/telegram/webhook/"
STATE = "/api/v1/me/telegram/"
CODE = "/api/v1/me/telegram/code/"
SECRET = {"HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN": "test-telegram-webhook-secret"}
_ids = itertools.count(1)


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()  # the fake's calls, the reply limit and the throttles
    yield
    cache.clear()


def make(email: str = "priya.sharma@example.com", **fields: Any) -> Any:
    fields.setdefault("full_name", "Priya Sharma")
    return get_user_model().objects.create_user(email=email, password="Strong-pass-2026", **fields)


@pytest.fixture
def member():
    TelegramSettings.objects.update_or_create(defaults={"open_to_members": True})
    return make(phone=PHONE)


def api(user: Any) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def message(chat: int = CHAT, **content: Any) -> dict[str, Any]:
    sender = {"id": chat, "first_name": "Priya", "username": "priya_s", "is_bot": False}
    sender["language_code"] = content.pop("language_code", "en")
    return {
        "update_id": next(_ids),
        "message": {"chat": {"id": chat, "type": "private"}, "from": sender, **content},
    }


def contact(number: str, owner: int | None = CHAT, chat: int = CHAT) -> dict[str, Any]:
    card: dict[str, Any] = {"phone_number": number, "first_name": "Priya"}
    if owner is not None:
        card["user_id"] = owner
    return message(chat, contact=card)


def membership(status: str, chat: int = CHAT) -> dict[str, Any]:
    return {
        "update_id": next(_ids),
        "my_chat_member": {
            "chat": {"id": chat, "type": "private"},
            "new_chat_member": {"status": status},
        },
    }


def new_code(user: Any) -> str:
    response = api(user).post(CODE, {"consent": True}, format="json")
    assert response.status_code == 201, response.json()
    return str(response.json()["url"]).partition("?start=")[2]


def link(user: Any, chat: int = CHAT) -> TelegramAccount:
    updates.receive(message(chat, text=f"/start {new_code(user)}"))
    return TelegramAccount.objects.get(user=user)


def post(update: Any, **headers: str) -> Any:
    return Client().post(WEBHOOK, update, content_type="application/json", **(headers or SECRET))


@pytest.fixture
def deliver(django_capture_on_commit_callbacks):
    """Hands an update to the bot and runs the answers it queued."""

    def run(update: dict[str, Any]) -> None:
        with django_capture_on_commit_callbacks(execute=True):
            updates.receive(update)

    return run
