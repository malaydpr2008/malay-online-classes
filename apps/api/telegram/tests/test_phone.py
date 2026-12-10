"""US1: sharing the phone (FR-008 to FR-011, SC-002)."""

import pytest
from django.test import Client

from accounts.models import User
from telegram import fake
from telegram.models import HandledUpdate, TelegramAccount

from .conftest import CHAT, PHONE, STATE, api, contact, link, make

pytestmark = pytest.mark.django_db
OTHER = "+919111111111"


def state(user: User) -> str:
    return api(User.objects.get(pk=user.pk)).get(STATE).json()["phone"]


@pytest.mark.parametrize("shared", [PHONE, PHONE[1:], "+91 98765-43210"])
def test_the_same_number_is_verified(member, deliver, shared):
    link(member)
    deliver(contact(shared))
    member.refresh_from_db()
    assert member.phone_verified and member.phone_verified_at
    assert "verified" in fake.texts(CHAT)[0]
    assert fake.calls(CHAT)[0]["params"]["reply_markup"] == {"remove_keyboard": True}
    assert state(member) == "verified"
    assert api(member).get("/api/v1/me/").json()["phone_verified"] is True


def test_a_profile_without_a_phone_gets_it_and_is_not_asked_again(member, deliver):
    User.objects.filter(pk=member.pk).update(phone="")
    link(member)
    deliver(contact(PHONE[1:]))
    member.refresh_from_db()
    assert member.phone == PHONE
    assert member.phone_verified
    assert "saved" in fake.texts(CHAT)[0]
    browser = Client()
    browser.force_login(member)
    assert browser.get("/api/v1/me/session/").json()["user"]["ask_phone"] is False


def test_a_different_number_is_neither_verified_nor_kept(member, deliver, caplog):
    link(member)
    deliver(contact(OTHER))
    member.refresh_from_db()
    assert member.phone == PHONE
    assert not member.phone_verified
    assert state(member) == "mismatch"
    assert "different" in fake.texts(CHAT)[0]
    account = TelegramAccount.objects.filter(user=member)
    everything = f"{list(account.values())} {list(HandledUpdate.objects.values())} {caplog.text}"
    assert OTHER not in everything and OTHER[1:] not in everything
    assert OTHER not in str(User.objects.filter(pk=member.pk).values())


def test_sharing_the_right_number_afterwards_clears_the_mismatch(member, deliver):
    link(member)
    deliver(contact(OTHER))
    assert api(member).patch("/api/v1/me/", {"phone": OTHER}, format="json").status_code == 200
    deliver(contact(OTHER))
    assert state(member) == "verified"


@pytest.mark.parametrize("owner", [CHAT + 5, None])
def test_someone_elses_contact_card_is_refused(member, deliver, owner):
    link(member)
    deliver(contact(PHONE, owner=owner))
    member.refresh_from_db()
    assert not member.phone_verified
    assert HandledUpdate.objects.latest("pk").outcome == "not_own_contact"
    assert "your own number" in fake.texts(CHAT)[0]


def test_a_changed_phone_is_no_longer_verified_however_it_changes(member, deliver):
    link(member)
    deliver(contact(PHONE))
    assert api(User.objects.get(pk=member.pk)).get("/api/v1/me/").json()["phone_verified"]
    body = {"phone": "091111 11111"}
    answer = api(User.objects.get(pk=member.pk)).patch("/api/v1/me/", body, format="json")
    assert answer.json()["phone_verified"] is False
    # back to the proven number, then changed by something that saves the whole row (the admin)
    User.objects.filter(pk=member.pk).update(phone=PHONE)
    member.refresh_from_db()
    assert member.phone_verified
    member.phone = OTHER
    member.save()
    member.refresh_from_db()
    assert not member.phone_verified


def test_no_phone_is_never_verified():
    user = make()
    assert user.verified_phone == "" and not user.phone_verified


def test_a_family_may_share_one_number(member, deliver):
    link(member)
    sibling = make("sibling@example.com", phone=PHONE)
    link(sibling, chat=CHAT + 1)
    deliver(contact(PHONE))
    deliver(contact(PHONE, owner=CHAT + 1, chat=CHAT + 1))
    assert User.objects.filter(verified_phone=PHONE).count() == 2


def test_a_stranger_sharing_a_phone_leaves_nothing(deliver):
    deliver(contact(PHONE))
    assert not TelegramAccount.objects.exists()
    assert HandledUpdate.objects.get().outcome == "stranger"
