"""022 SC-001: 5,000 members in under 5 minutes, measured as 500 in 30 seconds with a Telegram that
takes 100 ms to answer, under the real limits."""

import time

import pytest
from django.contrib.auth import get_user_model

from telegram import fake, posts
from telegram.models import Post, TelegramAccount

from .groups import make_post

pytestmark = pytest.mark.django_db
PEOPLE, SECONDS = 500, 30


def test_500_members_in_30_seconds(monkeypatch, django_capture_on_commit_callbacks):
    User = get_user_model()
    users = User.objects.bulk_create(
        [User(email=f"fast{n}@example.com", password="!") for n in range(PEOPLE)]
    )
    TelegramAccount.objects.bulk_create(
        [TelegramAccount(user=user, tg_user_id=10_000 + n) for n, user in enumerate(users)]
    )
    real, sent = fake.FakeTransport.send, []

    def slow(self, method, params, timeout, files=None):
        time.sleep(0.1)
        sent.append((int(time.time()), params["chat_id"]))
        return real(self, method, params, timeout, files)

    monkeypatch.setattr(fake.FakeTransport, "send", slow)
    post = make_post(to="members")
    started = time.monotonic()
    with django_capture_on_commit_callbacks(execute=True):
        posts.send(post)
    took = time.monotonic() - started
    post = Post.objects.get(pk=post.pk)
    assert (post.status, post.counts) == ("sent", {"sent": PEOPLE})
    assert len({chat for _, chat in sent}) == len(sent) == PEOPLE  # nobody twice
    assert took < SECONDS, f"{took:.1f} s"
