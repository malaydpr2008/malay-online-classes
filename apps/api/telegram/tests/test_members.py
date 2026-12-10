"""021 US4: who is in our chats, as far as we may know, and what staff can do (FR-020, FR-021)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from telegram import fake
from telegram.models import Membership

from .groups import GROUP, admin_client, connected, make_chat, moved

pytestmark = pytest.mark.django_db
PERSON = 900_001


@pytest.fixture
def chat():
    return make_chat()


@pytest.fixture
def user():
    return connected("m@example.com", PERSON, full_name="Meera Joshi")


def test_coming_and_going_is_followed(chat, user, deliver):
    deliver(moved(PERSON, "member"))
    row = Membership.objects.get()
    assert (row.chat, row.user, row.state) == (chat, user, "in") and row.joined_at
    deliver(moved(PERSON, "left"))
    row.refresh_from_db()
    assert row.state == "left"
    deliver(moved(PERSON, "kicked"))
    row.refresh_from_db()
    assert row.state == "removed"


@pytest.mark.parametrize("person", [PERSON, 5])
def test_people_we_do_not_know_are_not_recorded(chat, person, deliver):
    deliver(moved(person, "member"))
    assert not Membership.objects.exists()


def test_a_member_muted_in_telegram_shows_as_muted(chat, user, deliver):
    until = int((timezone.now() + timedelta(hours=2)).timestamp())
    limited = {"is_member": True, "can_send_messages": False}
    deliver(moved(PERSON, "restricted", until_date=until, **limited))
    row = Membership.objects.get()
    assert row.state == "in" and row.is_muted
    deliver(moved(PERSON, "restricted", until_date=0, **limited))  # for good
    row.refresh_from_db()
    assert row.is_muted
    deliver(moved(PERSON, "member"))
    row.refresh_from_db()
    assert not row.is_muted


@pytest.fixture
def act(chat, user, deliver):
    """Staff choose something for the member on the chat's page."""
    deliver(moved(PERSON, "member"))
    client, row = admin_client(), Membership.objects.get()
    url = f"/cms-admin/telegram/chats/{chat.pk}/"

    def run(what: str) -> tuple[str, Membership]:
        form = {"action": "person", "person": row.pk, "what": what}
        html = client.post(url, form, follow=True).content.decode()
        row.refresh_from_db()
        return html, row

    return run


def test_mute_and_let_write_again(act):
    html, row = act("1d")
    call = fake.calls(GROUP)[-1]
    assert call["method"] == "restrictChatMember" and call["params"]["user_id"] == PERSON
    assert set(call["params"]["permissions"].values()) == {False}
    assert row.is_muted and "Muted until" in html
    html, row = act("unmute")
    assert set(fake.calls(GROUP)[-1]["params"]["permissions"].values()) == {True}
    assert not row.is_muted and "Muted until" not in html


def test_remove_and_allow_back(act):
    html, row = act("remove")
    assert row.state == "removed" and "Allow back" in html
    assert fake.methods(GROUP)[-1] == "banChatMember"
    html, row = act("allow")
    assert row.state == "left" and 'data-testid="chat-nobody"' in html
    assert fake.calls(GROUP)[-1]["params"]["only_if_banned"] is True


def test_a_refusal_is_told_and_changes_nothing(act):
    fake.fail_next(GROUP, 400, reason="Bad Request: user is an administrator of the chat")
    html, row = act("remove")
    assert row.state == "in" and "An admin of the chat" in html
