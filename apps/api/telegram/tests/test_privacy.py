"""US2, SC-004: nobody else sees a member's Telegram; export and deletion cover it (FR-016)."""

from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone

from accounts import privacy
from accounts.models import ConsentRecord
from profiles.tests.test_privacy import _gets, _path
from telegram.models import (
    Chat,
    Event,
    EventAnswer,
    JoinRequest,
    LinkCode,
    MemberDelivery,
    Membership,
    TelegramAccount,
)

from .conftest import CHAT, PHONE, api, contact, link, make
from .groups import GROUP, make_chat, make_event, make_post

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("who", ["member", "visitor"])
def test_no_endpoint_shows_another_members_telegram(member, deliver, who):
    link(member)
    deliver(contact(PHONE))
    client = Client(raise_request_exception=False)
    if who == "member":
        client.force_login(make("other@example.com"))
    leaks = []
    for route, _ in _gets():
        response = client.get(_path(route, member.pk))
        if getattr(response, "streaming", False):
            continue
        body = response.content.decode("utf-8", errors="replace")
        leaks += [f"{route}: {s}" for s in (str(CHAT), "priya_s", PHONE) if s in body]
    assert leaks == []


def test_the_members_own_answers_never_hold_the_telegram_id(member):
    link(member)
    for url in ("/api/v1/me/", "/api/v1/me/telegram/", "/api/v1/me/consents/"):
        assert str(CHAT) not in api(member).get(url).content.decode()


def test_the_export_holds_the_connection_and_every_choice(member, deliver):
    assert privacy.export_payload(member)["telegram"] is None
    link(member)
    deliver(contact(PHONE))
    api(member).patch("/api/v1/me/telegram/", {"updates": False}, format="json")
    member.refresh_from_db()
    payload = privacy.export_payload(member)
    assert payload["format_version"] == 10
    assert payload["telegram"]["tg_user_id"] == CHAT
    assert payload["telegram"]["updates_off_at"] is not None
    assert payload["profile"]["phone_verified_at"] is not None
    choices = {c["action"] for c in payload["consents"] if c["purpose"] == "telegram_updates"}
    assert choices == {"given", "withdrawn"}


def test_the_consent_list_tells_given_from_withdrawn(member):
    link(member)
    api(member).delete("/api/v1/me/telegram/")
    rows = api(member).get("/api/v1/me/consents/").json()
    assert [row["action"] for row in rows] == ["withdrawn", "given"]
    assert {row["purpose"] for row in rows} == {"telegram_updates"}


def test_deleting_the_account_removes_everything(member):
    link(member)
    LinkCode.objects.create(
        user=member, code_hash="x", consent_text_version="1", expires_at=timezone.now()
    )
    member.is_active = False
    member.deletion_scheduled_for = timezone.now() - timedelta(minutes=1)
    member.save()
    assert privacy.purge_deleted_accounts() == 1
    assert not TelegramAccount.objects.exists()
    assert not LinkCode.objects.exists()
    assert not ConsentRecord.objects.exists()


def test_groups_and_requests_are_exported_and_leave_with_the_connection(member):
    link(member)
    here, other = make_chat(title="Class 9"), make_chat(GROUP - 1, title="Class 10")
    Membership.objects.create(chat=here, user=member, joined_at=timezone.now())
    JoinRequest.objects.create(chat=other, user=member)
    found = privacy.export_payload(member)["telegram"]
    assert [(row["title"], row["state"]) for row in found["groups"]] == [("Class 9", "in")]
    assert [(r["title"], r["state"]) for r in found["join_requests"]] == [("Class 10", "waiting")]
    api(member).delete("/api/v1/me/telegram/")
    assert not Membership.objects.exists() and not JoinRequest.objects.exists()
    assert Chat.objects.count() == 2


# ── slice 022 (FR-021) ───────────────────────────────────────────────────────────────────────


@pytest.fixture
def answered(member):
    link(member)
    event = make_event(title="Doubt session", status="announced")
    event.answers.create(person="me", user=member, answer="going")
    event.answers.create(person="visitor", answer="going")
    Event.objects.update(going=2)
    now = timezone.now()
    post = make_post(to="members", status="sent", sent_at=now, body="<p>Secret words</p>")
    MemberDelivery.objects.create(post=post, user=member, status="sent", sent_at=now)
    other = make_post(to="members", status="sent", sent_at=now)
    MemberDelivery.objects.create(post=other, user=member, status="off")
    return event


def test_answers_and_messages_are_exported(member, answered):
    found = privacy.export_payload(member)["telegram"]
    (event,), (message,) = found["events"], found["messages"]
    assert (event["title"], event["answer"]) == ("Doubt session", "going")
    assert message["status"] == "sent" and set(message) == {"status", "sent_at"}


def test_disconnecting_takes_them_away_and_the_number_follows(
    member, answered, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        api(member).delete("/api/v1/me/telegram/")
    assert EventAnswer.objects.get().person == "visitor"
    assert not MemberDelivery.objects.exists()
    assert Event.objects.get().numbers == [1, 0, 0]


def test_so_does_deleting_the_account(member, answered, django_capture_on_commit_callbacks):
    member.is_active = False
    member.deletion_scheduled_for = timezone.now() - timedelta(minutes=1)
    member.save()
    with django_capture_on_commit_callbacks(execute=True):
        assert privacy.purge_deleted_accounts() == 1
    assert Event.objects.get().numbers == [1, 0, 0]


def test_records_of_messages_go_after_90_days_and_the_numbers_stay(member, answered):
    from telegram import tasks
    from telegram.models import Post

    old = timezone.now() - timedelta(days=91)
    Post.objects.update(sent_at=old, counts={"sent": 1})
    tasks.purge.run()
    assert not MemberDelivery.objects.exists()
    assert set(Post.objects.values_list("counts__sent", flat=True)) == {1}
