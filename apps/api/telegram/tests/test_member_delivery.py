"""022 US2: a message reaches every member who wants it once, whatever Telegram answers (FR-014 to
FR-019, SC-002)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from telegram import client, fake, member_delivery, posts, tasks
from telegram.models import MemberDelivery, Post, TelegramAccount

from .groups import connected, document, make_post

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _quick(settings, tmp_path, monkeypatch):
    settings.MEDIA_ROOT = str(tmp_path)
    # tasks run at once in tests: a message that has to wait would call itself for ever
    real = tasks.message_members.apply_async

    def now_only(*args, **options):
        return None if "countdown" in options else real(*args, **options)

    monkeypatch.setattr(tasks.message_members, "apply_async", now_only)
    monkeypatch.setattr(member_delivery.limits, "wait_for_member", lambda: 0.0)


@pytest.fixture
def run(django_capture_on_commit_callbacks):
    def act(post: Post, action=posts.send, **options) -> Post:
        with django_capture_on_commit_callbacks(execute=True):
            action(post, **options)
        return Post.objects.get(pk=post.pk)

    return act


def members(number: int, **fields):
    return [connected(f"m{n}@example.com", 500 + n, **fields) for n in range(number)]


def states(post: Post) -> list[str]:
    return list(post.member_deliveries.order_by("pk").values_list("status", flat=True))


def test_everybody_gets_it_once(run):
    members(60)
    post = run(make_post(to="members", buttons=(("Open", "https://a.in/"),)))
    assert (post.status, post.counts) == ("sent", {"sent": 60})
    for n in range(60):
        (call,) = fake.calls(500 + n)
        assert call["method"] == "sendMessage" and call["params"]["reply_markup"]
    with pytest.raises(posts.NotNow, match="already sent"):
        posts.send(post)
    tasks.message_members.run(post.pk)
    assert len(fake.calls(500)) == 1


def test_those_who_stopped_or_blocked_get_nothing(run):
    users = members(3)
    TelegramAccount.objects.filter(user=users[0]).update(updates_off_at=timezone.now())
    TelegramAccount.objects.filter(user=users[1]).update(blocked_at=timezone.now())
    post = run(make_post(to="members"))
    assert post.counts == {"sent": 1}
    assert fake.calls(500) == [] and fake.calls(501) == []


def test_who_stops_while_it_goes_out_does_not_get_it(run, monkeypatch):
    users = members(3)
    with monkeypatch.context() as patch:
        patch.setattr(tasks.message_members, "delay", lambda pk: None)
        post = run(make_post(to="members"))
    TelegramAccount.objects.filter(user=users[1]).update(updates_off_at=timezone.now())
    users[2].is_active = False
    users[2].save()
    tasks.message_members.run(post.pk)
    post.refresh_from_db()
    assert (post.status, states(post)) == ("sent", ["sent", "off", "off"])
    assert fake.calls(501) == [] and fake.calls(502) == []


def test_somebody_who_blocked_the_bot_is_no_failure(run):
    users = members(2)
    fake.fail_next(500, 403, reason="Forbidden: bot was blocked by the user")
    post = run(make_post(to="members"))
    assert (post.status, post.counts) == ("sent", {"blocked": 1, "sent": 1})
    assert TelegramAccount.objects.get(user=users[0]).blocked_at is not None
    assert not posts.failed().exists()


def test_failures_are_told_and_tried_again(run):
    members(3)
    fake.fail_next(501, 400, reason="Bad Request: chat not found")
    post = run(make_post(to="members"))
    assert (post.status, post.counts) == ("partly_failed", {"sent": 2, "failed": 1})
    assert post.member_deliveries.get(status="failed").error == member_delivery.GONE
    assert posts.failed().count() == 1
    post = run(post, posts.retry)
    assert (post.status, post.counts) == ("sent", {"sent": 3})
    assert len(fake.calls(500)) == 1


def test_no_answer_is_never_repeated_by_itself(run, monkeypatch):
    members(1)

    def lost(self, method, params, timeout, files=None):
        raise client.Outage("sendMessage: ReadTimeout", maybe_done=True)

    with monkeypatch.context() as patch:
        patch.setattr(fake.FakeTransport, "send", lost)
        post = run(make_post(to="members"))
    assert (post.status, states(post)) == ("failed", ["unknown"])
    tasks.due.run()
    assert fake.calls(500) == []
    with pytest.raises(posts.NotNow):
        posts.retry(post)
    assert run(post, posts.retry, unsure=True).counts == {"sent": 1}


def test_slow_down_stops_everybody_for_as_long_as_asked(run):
    members(2)
    fake.fail_next(500, 429)
    post = run(make_post(to="members"))
    assert (post.status, sorted(states(post))) == ("sending", ["sent", "waiting"])
    row = post.member_deliveries.get(status="waiting")
    assert row.tries == 0 and row.not_before > timezone.now()
    MemberDelivery.objects.update(not_before=timezone.now() - timedelta(seconds=1))
    assert member_delivery.run(post.pk) is None
    post.refresh_from_db()
    assert (post.status, post.counts) == ("sent", {"sent": 2})


def test_an_outage_is_tried_four_times(run):
    members(1)
    fake.fail_next(500, 500, 500, 500, 500)
    post = run(make_post(to="members"))
    for _ in range(3):
        assert states(post) == ["waiting"]
        MemberDelivery.objects.update(not_before=None)
        member_delivery.run(post.pk)
    post.refresh_from_db()
    assert (post.status, states(post)) == ("failed", ["failed"])


def test_only_one_worker_is_on_it(run, monkeypatch):
    members(1)
    with monkeypatch.context() as patch:
        patch.setattr(tasks.message_members, "delay", lambda pk: None)
        post = run(make_post(to="members"))
    member_delivery.cache.add(member_delivery._lock(post.pk), 1, 60)
    assert member_delivery.run(post.pk) is None and fake.calls(500) == []
    member_delivery.cache.delete(member_delivery._lock(post.pk))
    row = post.member_deliveries.get()
    assert [found.pk for found in member_delivery._claim(post, 5)] == [row.pk]
    assert member_delivery._claim(post, 5) == []


def test_stop_sending(run, monkeypatch):
    members(4)
    monkeypatch.setattr(member_delivery, "CHUNK", 2)
    real = member_delivery._send

    def then_stop(post, rows, messages):
        answer = real(post, rows, messages)
        if Post.objects.get(pk=post.pk).status == "sending":
            posts.stop(post)  # staff press the button after the first two
        return answer

    monkeypatch.setattr(member_delivery, "_send", then_stop)
    post = run(make_post(to="members"))
    assert (post.status, post.counts) == ("stopped", {"sent": 2, "stopped": 2})
    assert fake.calls(502) == [] and fake.calls(503) == []
    with pytest.raises(posts.NotNow):
        posts.stop(post)


def test_each_reads_it_in_their_language(run):
    members(1)
    connected("hindi@example.com", 600, preferred_language="hi")
    post = run(make_post(to="members", body="<p>Hello</p>", body_hi="<p>नमस्ते</p>"))
    assert (fake.texts(500), fake.texts(600)) == (["Hello"], ["नमस्ते"])
    Post.objects.filter(pk=post.pk).update(body_hi="<p>सुनिए</p>")
    run(Post.objects.get(pk=post.pk), posts.change, action="edit")
    assert fake.texts(500)[-1] == "Hello" and fake.texts(600)[-1] == "सुनिए"
    assert fake.methods(600) == ["sendMessage", "editMessageText"]


def test_a_file_is_uploaded_once(run):
    members(5)
    post = run(make_post(to="members", kind="document", document=document()))
    uploads = [call for n in range(5) for call in fake.calls(500 + n) if call.get("files")]
    assert post.counts == {"sent": 5} and len(uploads) == 1
    assert fake.calls(504)[0]["params"]["document"] == "document-0"


def test_a_message_that_cannot_be_built_says_why(run):
    members(1)
    post = make_post(to="members", kind="document")
    with pytest.raises(posts.NotNow, match="no document"):
        posts.send(post)
    with_file = make_post(to="members", body="<p></p>", status="scheduled")
    Post.objects.filter(pk=with_file.pk).update(send_at=timezone.now())
    run(with_file, lambda post: posts.start_due())
    with_file.refresh_from_db()
    assert (with_file.status, with_file.counts) == ("failed", {"failed": 1})


def test_nobody_matches():
    with pytest.raises(posts.NotNow, match="Nobody would get it"):
        posts.send(make_post(to="members"))


def test_delete_everywhere_within_two_days(run):
    members(3)
    post = run(make_post(to="members"))
    fake.fail_next(500, 403, reason="Forbidden: bot was blocked by the user")
    post = run(post, posts.change, action="delete")
    assert (post.status, post.counts) == ("sent", {"sent": 1, "deleted": 2})
    assert post.member_deliveries.get(status="sent").note == "The bot is blocked there."
    post = run(post, posts.change, action="delete")
    assert (post.status, post.counts) == ("deleted", {"deleted": 3})
    assert fake.calls(501)[-1]["method"] == "deleteMessages" and len(fake.calls(501)) == 2


def test_after_two_days_telegram_keeps_it(run):
    members(1)
    post = run(make_post(to="members"))
    Post.objects.filter(pk=post.pk).update(sent_at=timezone.now() - timedelta(hours=49))
    with pytest.raises(posts.NotNow, match="48 hours"):
        posts.change(Post.objects.get(pk=post.pk), "delete")
    with pytest.raises(posts.NotNow, match="pinned"):
        posts.change(post, "pin")


def test_a_stopped_worker_is_picked_up(run, monkeypatch, django_capture_on_commit_callbacks):
    members(2)
    with monkeypatch.context() as patch:
        patch.setattr(tasks.message_members, "delay", lambda pk: None)
        post = run(make_post(to="members"))
    first = post.member_deliveries.first()
    long_ago = timezone.now() - timedelta(minutes=11)
    MemberDelivery.objects.filter(pk=first.pk).update(status="sending", claimed_at=long_ago)
    with django_capture_on_commit_callbacks(execute=True):
        tasks.due.run()
    post.refresh_from_db()
    assert (post.status, states(post)) == ("partly_failed", ["unknown", "sent"])
    assert fake.calls(500) == []  # it may have arrived: not again


def test_one_that_is_being_worked_on_is_left_alone(run, monkeypatch):
    members(1)
    with monkeypatch.context() as patch:
        patch.setattr(tasks.message_members, "delay", lambda pk: None)
        post = run(make_post(to="members"))
        post.member_deliveries.update(claimed_at=timezone.now())  # it waits for a second try
        seen: list[int] = []
        patch.setattr(tasks.message_members, "delay", seen.append)
        tasks.due.run()
        assert seen == []
        post.member_deliveries.update(claimed_at=timezone.now() - timedelta(minutes=2))
        tasks.due.run()
        assert seen == [post.pk]


def test_the_authors_own_look_has_both_languages(run):
    user = connected("me@example.com", 700)
    post = make_post(to="members", body="<p>Hello</p>", body_hi="<p>नमस्ते</p>")
    run(post, posts.show_me, user=user)
    assert fake.texts(700) == ["Hello", "नमस्ते"]
    assert not MemberDelivery.objects.exists()


def test_three_a_week_are_many():
    now = timezone.now()
    for days in (1, 6, 8):
        make_post(to="members", status="sent", sent_at=now - timedelta(days=days))
    make_post(status="sent", sent_at=now)
    assert posts.this_week() == 2
