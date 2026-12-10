"""021 FR-023, SC-005: what people write in our groups reaches the bot and leaves no trace."""

import logging

import pytest

from telegram import fake
from telegram.models import HandledUpdate

from .conftest import message, post
from .groups import GROUP, make_chat, said

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "content",
    [
        {"text": "My number is 98765 43210"},
        {"text": "/start"},
        {"text": "/stop@MalayOnlineClassesBot"},
        {"photo": [{"file_id": "x"}], "caption": "private"},
        {"contact": {"phone_number": "919876543210", "user_id": 999}},
        {"new_chat_members": [{"id": 5}]},
        {"message_thread_id": 5, "is_topic_message": True, "text": "in a topic"},
    ],
)
def test_ordinary_messages_cost_nothing(content, caplog, django_assert_num_queries):
    make_chat()
    update = said(**content)
    with caplog.at_level(logging.DEBUG, logger="telegram"), django_assert_num_queries(0):
        assert post(update).status_code == 200
    assert not HandledUpdate.objects.exists()
    assert fake.calls(GROUP) == []
    assert caplog.text == ""


def test_an_old_topic_is_looked_up_once_a_day():
    make_chat(is_forum=True)
    start = {"message_id": 6, "forum_topic_created": {"name": "Geometry"}}
    for _ in range(3):
        post(said(message_thread_id=6, is_topic_message=True, reply_to_message=start, text="x"))
    assert HandledUpdate.objects.count() == 1


def test_private_messages_are_still_answered(django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        post(message(text="hello"))
    assert HandledUpdate.objects.count() == 1


def test_a_group_we_do_not_know_changes_nothing():
    post(said(new_chat_title="Somebody else's"))
    assert HandledUpdate.objects.get().kind == "ignored"
