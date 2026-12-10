"""Telegram's calls to us (FR-017, FR-018, SC-006)."""

import json

import pytest

from telegram import fake, updates
from telegram.models import HandledUpdate, TelegramAccount

from .conftest import CHAT, PHONE, SECRET, contact, link, message, post

pytestmark = pytest.mark.django_db


def test_a_call_without_the_secret_is_refused(member):
    update = message(text="/stop")
    for headers in (
        {"HTTP_X_OTHER": "x"},
        {"HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN": ""},
        {"HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN": "guess"},
    ):
        assert post(update, **headers).status_code == 403
    assert not HandledUpdate.objects.exists()


def test_without_a_token_there_is_no_webhook(settings):
    settings.TELEGRAM_BOT_TOKEN = ""
    assert post(message(text="/start")).status_code == 404


def test_the_secret_is_derived_when_none_is_set(settings):
    from telegram.access import webhook_secret

    settings.TELEGRAM_WEBHOOK_SECRET = ""
    first = webhook_secret()
    assert len(first) == 64 and first.isalnum()  # Telegram allows A-Za-z0-9_- up to 256
    settings.TELEGRAM_BOT_TOKEN = "0:another"
    assert webhook_secret() != first


def test_the_same_update_is_handled_once(member, django_capture_on_commit_callbacks):
    link(member)
    update = message(text="/stop")
    with django_capture_on_commit_callbacks(execute=True):
        assert post(update).status_code == 200
        assert post(update).status_code == 200
    assert len(fake.texts(CHAT)) == 1
    assert HandledUpdate.objects.filter(kind="stop").count() == 1


def test_a_hundred_updates_are_each_handled_once():
    sent = [message(800_000 + n, text="hello") for n in range(100)]
    for update in [*sent, *sent]:
        assert post(update).status_code == 200
    assert HandledUpdate.objects.filter(kind="help", outcome="stranger").count() == 100


def test_nothing_of_the_content_is_stored(member):
    link(member)
    post(message(text="my secret sentence"))
    post(contact("+919000000009"))
    rows = json.dumps(list(HandledUpdate.objects.values()), default=str)
    assert "secret sentence" not in rows
    assert "9000000009" not in rows
    assert str(CHAT) not in rows


def test_a_bug_in_a_handler_is_recorded_not_repeated(member, monkeypatch, caplog):
    link(member)

    def broken(*args, **kwargs):
        raise ValueError(f"could not read {PHONE}")

    monkeypatch.setattr(updates.linking, "verify_phone", broken)
    assert post(contact(PHONE)).status_code == 200
    assert HandledUpdate.objects.filter(outcome="error").count() == 1
    assert "ValueError" in caplog.text
    assert PHONE not in caplog.text


@pytest.mark.parametrize("body", ["not json", "[]", "{}", '{"update_id": "x"}', "null"])
def test_unreadable_calls_do_no_harm(body, client):
    response = client.post(
        "/api/v1/telegram/webhook/", body, content_type="application/json", **SECRET
    )
    assert response.status_code == 200
    assert not HandledUpdate.objects.exists()


def test_groups_bots_and_other_updates_are_ignored(member):
    link(member)
    group = message(text="/disconnect")
    group["message"]["chat"]["type"] = "supergroup"
    robot = message(text="/disconnect")
    robot["message"]["from"]["is_bot"] = True
    poll = {"update_id": 10**9, "poll": {"id": "1"}}
    for update in (group, robot, poll):
        assert post(update).status_code == 200
    # what people write in a group is dropped before the database (021 FR-023)
    assert HandledUpdate.objects.filter(kind="ignored").count() == 2
    assert TelegramAccount.objects.filter(user=member).exists()


def test_a_flood_from_one_chat_is_not_answered_for_ever(deliver):
    for _ in range(30):
        deliver(message(text="hello"))
    assert len(fake.texts(CHAT)) == 20
