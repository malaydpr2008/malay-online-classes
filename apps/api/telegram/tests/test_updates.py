"""US2: the member stays in control (FR-012, FR-014, FR-015)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from accounts.models import ConsentRecord
from telegram import fake, tasks
from telegram.models import HandledUpdate, LinkCode, TelegramAccount

from .conftest import CHAT, PHONE, STATE, api, contact, link, membership, message, new_code

pytestmark = pytest.mark.django_db


def history(user) -> list[tuple[str, str]]:
    rows = ConsentRecord.objects.filter(user=user, purpose="telegram_updates").order_by("pk")
    return [(row.action, row.source) for row in rows]


def updates_on(user) -> bool:
    return api(user).get(STATE).json()["updates"]


def test_stop_and_start_in_the_bot(member, deliver):
    link(member)
    deliver(message(text="/stop"))
    assert updates_on(member) is False
    deliver(message(text="/STOP@MalayOnlineClassesBot"))  # a repeat writes nothing new
    deliver(message(text="/start"))
    assert updates_on(member) is True
    assert history(member) == [
        ("given", "telegram"),
        ("withdrawn", "telegram"),
        ("given", "telegram"),
    ]
    assert len(fake.texts(CHAT)) == 3  # each command is answered, even with updates off


def test_the_website_switch(member):
    link(member)
    off = api(member).patch(STATE, {"updates": False}, format="json")
    assert off.status_code == 200 and off.json()["updates"] is False
    assert api(member).patch(STATE, {"updates": True}, format="json").json()["updates"] is True
    assert history(member)[1:] == [("withdrawn", "website"), ("given", "website")]


def test_the_switch_needs_a_connection(member):
    assert api(member).patch(STATE, {"updates": False}, format="json").status_code == 409


@pytest.mark.parametrize("words", ["/disconnect", "This is not my account", "यह मेरा खाता नहीं है"])
def test_disconnecting_in_the_bot(member, deliver, words):
    link(member)
    deliver(contact(PHONE))
    deliver(message(text=words))
    assert not TelegramAccount.objects.exists()
    assert history(member)[-1] == ("withdrawn", "telegram")
    member.refresh_from_db()
    assert member.phone_verified  # the number was proven; that stays true
    assert api(member).get(STATE).json()["connected"] is False


def test_disconnecting_on_the_website_and_connecting_again(member):
    link(member)
    assert api(member).delete(STATE).status_code == 204
    assert api(member).delete(STATE).status_code == 204  # repeating it is fine
    assert history(member) == [("given", "telegram"), ("withdrawn", "website")]
    link(member)
    assert TelegramAccount.objects.filter(user=member).exists()


def test_disconnecting_after_stop_withdraws_once(member, deliver):
    link(member)
    deliver(message(text="/stop"))
    deliver(message(text="/disconnect"))
    assert [action for action, _ in history(member)] == ["given", "withdrawn"]


def test_blocking_and_unblocking(member, deliver):
    link(member)
    deliver(membership("kicked"))
    state = api(member).get(STATE).json()
    assert (state["blocked"], state["updates"]) == (True, True)
    deliver(membership("member"))
    assert api(member).get(STATE).json()["blocked"] is False
    assert fake.texts(CHAT) == []


def test_other_messages_get_a_short_help(member, deliver):
    link(member)
    deliver(message(text="When is the next class?"))
    deliver(message(photo=[{"file_id": "x"}]))
    assert all("/stop" in text for text in fake.texts(CHAT))
    assert len(fake.texts(CHAT)) == 2


def test_old_codes_and_updates_are_purged(member):
    new_code(member)
    LinkCode.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
    old = HandledUpdate.objects.create(update_id=1)
    HandledUpdate.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=8))
    HandledUpdate.objects.create(update_id=2)
    assert tasks.purge() == 2
    assert list(HandledUpdate.objects.values_list("update_id", flat=True)) == [2]
