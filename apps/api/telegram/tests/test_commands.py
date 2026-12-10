"""021: the pretend Telegram's group actions, and the demo chats."""

import json
from io import StringIO

import pytest
from django.core.management import CommandError, call_command

from accounts import roles
from telegram.models import Chat, Event, JoinRequest, Membership, Post, SavedText

from .groups import GROUP, STAFF_CHAT, connected

pytestmark = pytest.mark.django_db


def sent(chat: int) -> list[str]:
    out = StringIO()
    call_command("telegram_fake", "sent", chat=chat, stdout=out)
    return [call["method"] for call in json.loads(out.getvalue())]


def test_adding_the_bot_and_asking_to_join(django_capture_on_commit_callbacks):
    connected("staff@example.com", STAFF_CHAT, role=roles.ADMIN)
    call_command("telegram_fake", "group", "Class 9", chat=GROUP, topics=True)
    with django_capture_on_commit_callbacks(execute=True):
        call_command("telegram_fake", "added", chat=GROUP, by=STAFF_CHAT)
    chat = Chat.objects.get()
    assert (chat.title, chat.is_forum) == ("Class 9", True)
    Chat.objects.update(join_mode="approval", invite_link="https://t.me/+x")
    with django_capture_on_commit_callbacks(execute=True):
        call_command("telegram_fake", "join", chat=GROUP, by=STAFF_CHAT)
        call_command("telegram_fake", "join", chat=GROUP, by=5)
    assert sent(GROUP)[-2:] == ["approveChatJoinRequest", "declineChatJoinRequest"]


def test_the_pretend_telegram_is_refused_on_the_real_one(settings):
    settings.TELEGRAM_FAKE = False
    with pytest.raises(CommandError):
        call_command("telegram_fake", "added")


def test_the_demo_chats_are_made_once():
    call_command("seed_profiles")
    for _ in range(2):
        call_command("seed_telegram", stdout=StringIO())
    assert (Chat.objects.count(), Post.objects.count()) == (3, 2)
    assert (Event.objects.count(), SavedText.objects.count()) == (1, 1)
    assert (Membership.objects.count(), JoinRequest.objects.count()) == (4, 1)
    call_command("seed_telegram", volume=5, stdout=StringIO())
    assert Chat.objects.count() == 8
