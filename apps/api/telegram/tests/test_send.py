"""Sending: one door for messages we start, limits, retries, blocked (FR-013, FR-014, FR-020)."""

import logging
import re
from pathlib import Path
from unittest import mock

import pytest
from celery.exceptions import Retry

from telegram import fake, tasks
from telegram.messages import to_member
from telegram.models import TelegramAccount

from .conftest import CHAT, api, link, make, message

pytestmark = pytest.mark.django_db


def start(user, capture) -> bool:
    user.refresh_from_db()
    with capture(execute=True):
        return to_member(user, "test")


def test_a_connected_member_gets_the_message(member, django_capture_on_commit_callbacks):
    link(member)
    assert start(member, django_capture_on_commit_callbacks) is True
    assert "Telegram is working" in fake.texts(CHAT)[0]


@pytest.mark.parametrize("closed", ["not connected", "off", "blocked", "deletion requested"])
def test_the_door_is_closed(member, closed, deliver, django_capture_on_commit_callbacks):
    if closed != "not connected":
        link(member)
    if closed == "off":
        deliver(message(text="/stop"))
    if closed == "blocked":
        fake.fail_next(CHAT, 403)
        start(member, django_capture_on_commit_callbacks)
    if closed == "deletion requested":
        member.is_active = False
        member.save()
    before = len(fake.texts(CHAT))
    assert start(member, django_capture_on_commit_callbacks) is False
    assert len(fake.texts(CHAT)) == before


def test_stopping_after_it_was_queued_still_counts(member):
    account = link(member)
    api(member).patch("/api/v1/me/telegram/", {"updates": False}, format="json")
    tasks.send.run(chat_id=CHAT, text="late", account_id=account.pk)
    assert fake.texts(CHAT) == []


def test_a_message_never_follows_a_telegram_that_moved_to_another_account(member):
    account = link(member)
    old_pk = account.pk
    api(member).delete("/api/v1/me/telegram/")
    link(make("other@example.com"))
    tasks.send.run(chat_id=CHAT, text="late", account_id=old_pk)
    assert fake.texts(CHAT) == []


def test_a_refused_send_marks_the_bot_blocked(member):
    account = link(member)
    fake.fail_next(CHAT, 403)
    tasks.send.run(chat_id=CHAT, text="hi", account_id=account.pk)
    assert TelegramAccount.objects.get(pk=account.pk).blocked_at is not None


def test_slow_down_waits_as_long_as_asked():
    fake.fail_next(CHAT, 429)
    with (
        mock.patch.object(tasks.send, "retry", side_effect=Retry()) as retry,
        pytest.raises(Retry),
    ):
        tasks.send.run(chat_id=CHAT, text="hi")
    assert retry.call_args.kwargs["countdown"] == 3
    assert retry.call_args.kwargs["kwargs"]["failures"] == 0


def test_an_outage_is_retried_three_times_then_logged(caplog):
    fake.fail_next(CHAT, 500)
    with (
        mock.patch.object(tasks.send, "retry", side_effect=Retry()) as retry,
        pytest.raises(Retry),
    ):
        tasks.send.run(chat_id=CHAT, text="hi", failures=2)
    assert retry.call_args.kwargs["countdown"] == 60
    assert retry.call_args.kwargs["kwargs"]["failures"] == 3
    fake.fail_next(CHAT, 500)
    with caplog.at_level(logging.ERROR, logger="telegram.tasks"):
        tasks.send.run(chat_id=CHAT, text="private words", failures=3)
    assert "gave up" in caplog.text
    assert "private words" not in caplog.text and str(CHAT) not in caplog.text


def test_a_refusal_is_logged_not_retried(caplog):
    fake.fail_next(CHAT, 400)
    tasks.send.run(chat_id=CHAT, text="private words")
    assert "refused with 400" in caplog.text
    assert "private words" not in caplog.text and str(CHAT) not in caplog.text


def test_only_the_bots_answers_use_reply():
    """Everything else goes through `to_member`, which checks the member's choice."""
    app = Path(tasks.__file__).parent
    api_root = app.parent
    users = {
        path.relative_to(api_root).as_posix()
        for path in api_root.rglob("*.py")
        if ".venv" not in path.parts and "tests" not in path.parts
        for text in [path.read_text(encoding="utf-8")]
        if "telegram.messages import" in text or "from .messages import" in text
        if re.search(r"\breply\b", text)
    }
    assert users == {"telegram/updates.py"}
    senders = {
        path.name for path in app.glob("*.py") if "send.delay(" in path.read_text(encoding="utf-8")
    }
    assert senders == {"messages.py"}
