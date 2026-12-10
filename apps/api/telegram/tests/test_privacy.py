"""US2, SC-004: nobody else sees a member's Telegram; export and deletion cover it (FR-016)."""

from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone

from accounts import privacy
from accounts.models import ConsentRecord
from profiles.tests.test_privacy import _gets, _path
from telegram.models import Chat, JoinRequest, LinkCode, Membership, TelegramAccount

from .conftest import CHAT, PHONE, api, contact, link, make
from .groups import GROUP, make_chat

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
    assert payload["format_version"] == 7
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
