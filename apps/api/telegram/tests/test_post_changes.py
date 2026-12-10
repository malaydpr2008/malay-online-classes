"""021 US1: correct, pin and delete a post everywhere after it went out (FR-018)."""

import pytest

from telegram import fake, posts
from telegram.models import Post

from .groups import GROUP, make_chat, make_post

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _media(settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)


@pytest.fixture
def run(django_capture_on_commit_callbacks):
    def act(post: Post, action: str = "") -> Post:
        with django_capture_on_commit_callbacks(execute=True):
            posts.change(post, action) if action else posts.send(post)
        return Post.objects.get(pk=post.pk)

    return act


def last(chat: int = GROUP) -> tuple[str, dict]:
    call = fake.calls(chat)[-1]
    return call["method"], call["params"]


def test_a_text_is_corrected_in_every_chat(run):
    post = run(make_post(make_chat(), make_chat(GROUP - 1), buttons=(("A", "https://a.in/"),)))
    Post.objects.filter(pk=post.pk).update(body="<p>Corrected</p>")
    run(Post.objects.get(pk=post.pk), "edit")
    for chat in (GROUP, GROUP - 1):
        method, params = last(chat)
        assert method == "editMessageText" and params["text"] == "Corrected"
        assert params["message_id"] == 1 and params["reply_markup"]["inline_keyboard"]


@pytest.mark.parametrize(
    ("fields", "method", "buttons"),
    [
        ({"photos": 1}, "editMessageCaption", True),
        ({"photos": 2}, "editMessageCaption", False),
        ({"kind": "poll", "question": "?", "options": "a\nb"}, "editMessageReplyMarkup", True),
    ],
)
def test_each_kind_is_corrected_its_own_way(run, fields, method, buttons):
    post = run(make_post(make_chat(), **fields))
    run(post, "edit")
    used, params = last()
    assert used == method and ("reply_markup" in params) is buttons


def test_nothing_changed_is_not_a_problem(run):
    post = run(make_post(make_chat()))
    fake.fail_next(GROUP, 400, reason="Bad Request: message is not modified: …")
    run(post, "edit")
    assert post.deliveries.get().note == ""


def test_a_refused_change_is_noted_on_that_chat(run):
    post = run(make_post(make_chat(), make_chat(GROUP - 1)))
    fake.fail_next(GROUP, 400, reason="Bad Request: message to edit not found")
    run(post, "edit")
    notes = [row.note for row in post.deliveries.order_by("pk")]
    assert notes == ["The message was already deleted in Telegram.", ""]


def test_pinning_on_arrival_and_later(run):
    post = run(make_post(make_chat(), pin=True))
    assert fake.methods(GROUP) == ["sendMessage", "pinChatMessage"]
    assert post.deliveries.get().pinned
    run(post, "unpin")
    assert last()[0] == "unpinChatMessage" and not post.deliveries.get().pinned
    run(post, "pin")
    assert post.deliveries.get().pinned


def test_a_pin_telegram_refuses_leaves_the_post_sent(run):
    post = run(make_post(make_chat()))
    fake.fail_next(GROUP, 400, reason="Bad Request: not enough rights to pin a message")
    run(post, "pin")
    row = post.deliveries.get()
    assert row.status == "sent" and "isn't allowed" in row.note


def test_delete_everywhere(run):
    post = run(make_post(make_chat(), make_chat(GROUP - 1), photos=2))
    post = run(post, "delete")
    assert last() == ("deleteMessages", {"chat_id": GROUP, "message_ids": [1, 2]})
    assert post.status == "deleted"
    assert set(post.deliveries.values_list("status", flat=True)) == {"deleted"}
    with pytest.raises(posts.NotNow):
        posts.change(post, "delete")


def test_what_telegram_keeps_stays_listed(run):
    post = run(make_post(make_chat(), make_chat(GROUP - 1)))
    fake.fail_next(GROUP, 400, reason="Bad Request: message can't be deleted")
    post = run(post, "delete")
    assert post.status == "sent"
    assert post.deliveries.get(status="sent").note.startswith("Telegram keeps it")


def test_a_draft_is_in_no_chat():
    with pytest.raises(posts.NotNow):
        posts.change(make_post(make_chat()), "delete")
