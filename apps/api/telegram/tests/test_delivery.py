"""021 US1: a post reaches every chat once, whatever Telegram answers (FR-014 to FR-017, SC-002)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from telegram import client, delivery, fake, posts, reasons, tasks
from telegram.models import Delivery, Post

from .groups import (
    GROUP,
    STAFF_CHAT,
    connected,
    document,
    make_chat,
    make_post,
    make_topic,
)

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _quick(settings, tmp_path, monkeypatch):
    settings.MEDIA_ROOT = str(tmp_path)
    # tasks run at once in tests: a post that has to wait would call itself for ever
    real = tasks.deliver.apply_async

    def now_only(*args, **options):
        return None if "countdown" in options else real(*args, **options)

    monkeypatch.setattr(tasks.deliver, "apply_async", now_only)


@pytest.fixture
def started(django_capture_on_commit_callbacks):
    def run(post: Post, action=posts.send, **options) -> Post:
        with django_capture_on_commit_callbacks(execute=True):
            action(post, **options)
        return Post.objects.get(pk=post.pk)

    return run


@pytest.fixture
def queued(monkeypatch, started):
    """Started, but no worker took it yet."""

    def run(post: Post) -> Post:
        with monkeypatch.context() as patch:
            patch.setattr(tasks.deliver, "delay", lambda pk: None)
            return started(post)

    return run


def chats_(number: int):
    return [make_chat(GROUP - index) for index in range(number)]


def states(post: Post) -> list[str]:
    return list(post.deliveries.order_by("pk").values_list("status", flat=True))


def test_ten_chats_get_it_once_each(started):
    found = chats_(10)
    post = started(make_post(*found, buttons=(("Open", "https://example.in/x"),), silent=True))
    assert post.status == "sent" and post.sent_at is not None
    for chat in found:
        (call,) = fake.calls(chat.tg_chat_id)
        assert call["method"] == "sendMessage"
        assert call["params"]["text"] == "New <b>class</b> today"
        assert call["params"]["parse_mode"] == "HTML"
        assert call["params"]["disable_notification"] is True
        assert call["params"]["reply_markup"] == {
            "inline_keyboard": [[{"text": "Open", "url": "https://example.in/x"}]]
        }
    assert all(row.message_ids == [1] for row in post.deliveries.all())


def test_a_second_press_changes_nothing(started):
    chat = make_chat()
    post = make_post(chat)
    started(post)
    with pytest.raises(posts.NotNow, match="already sent"):
        posts.send(post)
    tasks.deliver.run(post.pk)
    assert len(fake.calls(GROUP)) == 1


def test_a_chat_another_worker_has_is_left_to_it(queued):
    post = queued(make_post(make_chat()))
    row = post.deliveries.get()
    Delivery.objects.filter(pk=row.pk).update(status="sending", claimed_at=timezone.now())
    delivery._deliver(post, row, delivery.build(post))  # it read the row a moment before
    assert fake.calls(GROUP) == []


def test_one_refusal_does_not_stop_the_others(started):
    found = chats_(3)
    fake.fail_next(GROUP - 1, 403, reason="Forbidden: bot was kicked from the supergroup chat")
    post = started(make_post(*found))
    assert post.status == "partly_failed"
    assert states(post) == ["sent", "failed", "sent"]
    assert post.deliveries.get(status="failed").error == reasons.REMOVED
    assert posts.failed().count() == 1


def test_only_the_failed_chats_are_tried_again(started):
    found = chats_(2)
    fake.fail_next(GROUP, 400, reason="Bad Request: not enough rights")
    post = started(make_post(*found))
    post = started(post, posts.retry)
    assert post.status == "sent"
    assert len(fake.calls(GROUP)) == 1 and len(fake.calls(GROUP - 1)) == 1
    with pytest.raises(posts.NotNow):
        posts.retry(post)


def test_no_answer_is_never_repeated_by_itself(started, monkeypatch):
    real = fake.FakeTransport.send

    def lost(self, method, params, timeout, files=None):
        if method == "sendMessage":
            raise client.Outage("sendMessage: ReadTimeout", maybe_done=True)
        return real(self, method, params, timeout, files)

    with monkeypatch.context() as patch:
        patch.setattr(fake.FakeTransport, "send", lost)
        post = started(make_post(make_chat()))
    assert (post.status, states(post)) == ("failed", ["unknown"])
    tasks.due.run()
    with pytest.raises(posts.NotNow):
        posts.retry(post)  # "try the failed ones again" leaves it alone
    assert fake.calls(GROUP) == []
    assert started(post, posts.retry, unsure=True).status == "sent"


def test_slow_down_waits_as_long_as_asked_and_is_no_failed_try(started):
    fake.fail_next(GROUP, 429)
    post = started(make_post(make_chat()))
    row = post.deliveries.get()
    assert (post.status, row.status, row.tries) == ("sending", "waiting", 0)
    assert row.not_before > timezone.now()
    assert delivery.run(post.pk) == pytest.approx(3, abs=2)
    post.deliveries.update(not_before=timezone.now() - timedelta(seconds=1))
    assert delivery.run(post.pk) is None
    assert Post.objects.get(pk=post.pk).status == "sent"


def test_an_outage_is_tried_four_times(started):
    fake.fail_next(GROUP, 500, 500, 500, 500)
    post = started(make_post(make_chat()))
    for _ in range(3):
        assert states(post) == ["waiting"]
        post.deliveries.update(not_before=None)
        delivery.run(post.pk)
    post.refresh_from_db()
    assert (post.status, states(post)) == ("failed", ["failed"])


def test_a_full_group_waits_and_the_others_do_not(started, monkeypatch):
    full, free = chats_(2)
    monkeypatch.setattr(
        delivery.limits, "wait_for_group", lambda chat, count=1: 30.0 if chat == GROUP else 0.0
    )
    post = started(make_post(full, free))
    assert states(post) == ["waiting", "sent"]
    assert fake.calls(GROUP) == []


def test_a_chat_the_bot_left_gets_its_own_answer(started):
    here, gone = chats_(2)
    post = make_post(here, gone)
    gone.removed_at = timezone.now()
    gone.save()
    post = started(post)
    assert states(post) == ["sent", "failed"]
    assert fake.calls(gone.tg_chat_id) == []


def test_topics_get_it_in_their_thread(started):
    chat = make_chat(is_forum=True)
    topic = make_topic(chat)
    post = make_post(chat)
    post.targets = [str(chat.pk), f"{chat.pk}:{topic.pk}"]
    post.save()
    started(post)
    threads = [call["params"].get("message_thread_id") for call in fake.calls(GROUP)]
    assert sorted(threads, key=bool) == [None, 77]


# ── photos, documents, polls ─────────────────────────────────────────────────────────────────


def test_photos_are_uploaded_once_and_reused(started):
    post = started(make_post(*chats_(3), photos=2))
    assert post.status == "sent"
    first, second, third = (fake.calls(GROUP - index)[0] for index in range(3))
    assert first["method"] == "sendMediaGroup" and set(first["files"]) == {"photo0", "photo1"}
    assert first["params"]["media"][0]["caption"] == "New <b>class</b> today"
    assert "caption" not in first["params"]["media"][1]
    for call in (second, third):
        assert "files" not in call
        assert [item["media"] for item in call["params"]["media"]] == ["photo-0", "photo-1"]
    assert all(len(row.message_ids) == 2 for row in post.deliveries.all())


def test_one_photo_keeps_its_buttons(started):
    post = started(make_post(make_chat(), photos=1, buttons=(("Open", "https://a.in/"),)))
    call = fake.calls(GROUP)[0]
    assert call["method"] == "sendPhoto" and call["params"]["reply_markup"]
    assert post.sent_files == ["photo-0"]  # the largest size


def test_a_photo_deleted_from_the_library_stops_the_post(started):
    post = make_post(make_chat(), photos=1)
    post.photos.get().image.delete()
    with pytest.raises(posts.NotNow, match="deleted from the library"):
        started(Post.objects.get(pk=post.pk))
    assert Post.objects.get(pk=post.pk).status == "draft"


def test_a_document_goes_with_its_name(started):
    started(make_post(make_chat(), kind="document", document=document()))
    call = fake.calls(GROUP)[0]
    assert call["method"] == "sendDocument"
    assert call["files"]["file0"].startswith("notes")


def test_polls_and_quizzes(started):
    poll = make_post(make_chat(), kind="poll", question="When?", options="Mon\n\n Tue ")
    poll.multiple = True
    poll.save()
    started(poll)
    quiz = make_post(
        make_chat(GROUP - 1),
        kind="quiz",
        question="2+2?",
        options="3\n4",
        correct=2,
        explanation="Count",
    )
    started(quiz)
    asked, tested = fake.calls(GROUP)[0]["params"], fake.calls(GROUP - 1)[0]["params"]
    assert asked["options"] == [{"text": "Mon"}, {"text": "Tue"}]
    assert asked["allows_multiple_answers"] is True and asked["is_anonymous"] is True
    assert tested["type"] == "quiz" and tested["correct_option_ids"] == [1]
    assert tested["explanation"] == "Count"


# ── before it goes ───────────────────────────────────────────────────────────────────────────


def test_a_post_for_nobody_or_without_text_does_not_go():
    with pytest.raises(posts.NotNow, match="at least one chat"):
        posts.send(make_post())
    with pytest.raises(posts.NotNow, match="no text"):
        posts.send(make_post(make_chat(), body="<p></p>"))


def test_show_me_reaches_only_its_author(django_capture_on_commit_callbacks):
    author = connected("author@example.com", STAFF_CHAT)
    post = make_post(make_chat())
    with django_capture_on_commit_callbacks(execute=True):
        posts.show_me(post, author)
    assert fake.methods(STAFF_CHAT) == ["sendMessage"] and fake.calls(GROUP) == []
    assert Post.objects.get(pk=post.pk).status == "draft"
    author.telegram.updates_off_at = timezone.now()
    author.telegram.save()
    with pytest.raises(posts.NotNow, match="Connect your own Telegram"):
        posts.show_me(post, author)


def test_a_scheduled_post_goes_at_its_minute(started, django_capture_on_commit_callbacks):
    post = make_post(make_chat())
    posts.schedule(post, timezone.now() + timedelta(minutes=5))
    tasks.due.run()
    assert fake.calls(GROUP) == []
    Post.objects.update(send_at=timezone.now())
    with django_capture_on_commit_callbacks(execute=True):
        tasks.due.run()
    with django_capture_on_commit_callbacks(execute=True):
        tasks.due.run()
    assert len(fake.calls(GROUP)) == 1
    assert Post.objects.get(pk=post.pk).status == "sent"


def test_a_schedule_can_be_taken_back_and_never_lies_in_the_past():
    post = make_post(make_chat())
    with pytest.raises(posts.NotNow, match="has passed"):
        posts.schedule(post, timezone.now() - timedelta(minutes=1))
    posts.schedule(post, timezone.now() + timedelta(hours=1))
    posts.unschedule(post)
    post.refresh_from_db()
    assert (post.status, post.send_at) == ("draft", None)


def test_after_a_stopped_worker_the_rest_still_goes(queued):
    post = queued(make_post(*chats_(2)))
    first = post.deliveries.order_by("pk").first()
    long_ago = timezone.now() - timedelta(minutes=11)
    Delivery.objects.filter(pk=first.pk).update(status="sending", claimed_at=long_ago)
    tasks.due.run()
    post.refresh_from_db()
    assert states(post) == ["unknown", "sent"]  # the first may have arrived: staff look
    assert post.status == "partly_failed"


def test_a_post_whose_last_step_was_lost_is_finished(queued):
    post = queued(make_post(make_chat()))
    post.deliveries.update(status="sent", message_ids=[1])
    tasks.due.run()
    post.refresh_from_db()
    assert post.status == "sent"
