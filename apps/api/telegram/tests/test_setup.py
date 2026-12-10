"""US3: a deploy registers the bot and never fails because of it (FR-021, FR-023)."""

import io
from pathlib import Path
from typing import Any

import pytest
from django.conf import settings as django_settings
from django.core.management import call_command
from django.core.management.base import CommandError

from telegram import client, fake

pytestmark = pytest.mark.django_db


def run() -> str:
    out = io.StringIO()
    call_command("telegram_setup", stdout=out)
    return out.getvalue()


def test_it_registers_the_webhook_and_the_commands_in_both_languages(settings):
    settings.SITE_URL = "https://example.in"
    assert "registered" in run()
    calls: dict[str, list[dict[str, Any]]] = {}
    for call in fake.calls():
        calls.setdefault(call["method"], []).append(call["params"])
    [webhook] = calls["setWebhook"]
    assert webhook["url"] == "https://example.in/api/v1/telegram/webhook/"
    assert webhook["secret_token"] == "test-telegram-webhook-secret"
    assert webhook["allowed_updates"] == [
        "message",
        "my_chat_member",
        "chat_join_request",
        "chat_member",
        "callback_query",
    ]
    assert [params.get("language_code") for params in calls["setMyCommands"]] == [None, "hi"]


def test_without_a_token_it_does_nothing(settings):
    settings.TELEGRAM_BOT_TOKEN = ""
    assert "stays off" in run()
    assert fake.calls() == []


def test_a_token_of_another_bot_registers_nothing(monkeypatch):
    monkeypatch.setattr(client, "call", lambda method, **kw: {"username": "SomeOtherBot"})
    assert "@SomeOtherBot" in run()
    assert fake.calls() == []


def test_telegram_being_down_does_not_fail_the_deploy():
    fake.fail_next(fake.NO_CHAT, 502)
    assert "answered 502" in run()


def test_setup_site_registers_the_bot():
    call_command("setup_site", stdout=io.StringIO())
    assert any(call["method"] == "setWebhook" for call in fake.calls())


def test_production_refuses_the_fake(settings):
    source = Path(django_settings.BASE_DIR, "config", "settings", "prod.py")
    assert "\nTELEGRAM_FAKE = False" in source.read_text(encoding="utf-8")
    settings.TELEGRAM_FAKE = False
    with pytest.raises(CommandError):
        call_command("telegram_fake", "sent")
