"""US1: the connect link and what pressing Start does (FR-003 to FR-006)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from accounts.models import ConsentRecord
from telegram import fake, linking, updates
from telegram.models import HandledUpdate, LinkCode, TelegramAccount, TelegramSettings

from .conftest import CHAT, CODE, STATE, api, link, make, message, new_code

pytestmark = pytest.mark.django_db


def outcome() -> str:
    return HandledUpdate.objects.latest("pk").outcome


def test_the_link_needs_the_tick(member):
    for body in ({}, {"consent": False}):
        assert api(member).post(CODE, body, format="json").status_code == 400
    assert not LinkCode.objects.exists()


def test_the_link_opens_our_bot_and_its_code_is_not_stored(member):
    response = api(member).post(CODE, {"consent": True}, format="json")
    url = response.json()["url"]
    assert url.startswith("https://t.me/MalayOnlineClassesBot?start=")
    code = url.partition("?start=")[2]
    assert len(code) <= 64
    assert LinkCode.objects.get().code_hash != code
    assert "no-store" in response["Cache-Control"]


def test_visitors_get_no_link(client):
    assert client.post(CODE, {"consent": True}).status_code in (401, 403)
    assert client.get(STATE).status_code in (401, 403)


def test_start_connects_records_the_consent_and_names_the_account(member, deliver):
    code = new_code(member)
    deliver(message(text=f"/start {code}"))
    account = TelegramAccount.objects.get(user=member)
    assert (account.tg_user_id, account.username) == (CHAT, "priya_s")
    consent = ConsentRecord.objects.get(user=member, purpose="telegram_updates")
    assert (consent.action, consent.source, consent.text_version) == ("given", "telegram", "1")
    [call] = fake.calls(CHAT)
    text = call["params"]["text"]
    assert "Priya S." in text and "p***@example.com" in text
    assert member.email not in text and "Sharma" not in text
    keyboard = call["params"]["reply_markup"]["keyboard"]
    assert keyboard[0][0]["request_contact"] is True
    assert keyboard[1][0]["text"] == "This is not my account"
    state = api(member).get(STATE).json()
    assert state["connected"] is True
    assert state["phone"] == "not_shared"
    assert "tg_user_id" not in state


def test_the_bot_speaks_the_members_language(deliver):
    TelegramSettings.objects.create(open_to_members=True)
    user = make(preferred_language="hi")
    deliver(message(text=f"/start {new_code(user)}", language_code="en"))
    assert "जुड़ गया" in fake.texts(CHAT)[0]


def test_a_member_without_a_name_is_named_by_email(deliver):
    TelegramSettings.objects.create(open_to_members=True)
    user = make(full_name="")
    deliver(message(text=f"/start {new_code(user)}"))
    assert "connected to p***@example.com" in fake.texts(CHAT)[0]


def test_a_code_works_once(member, deliver):
    code = new_code(member)
    deliver(message(text=f"/start {code}"))
    deliver(message(chat=CHAT + 1, text=f"/start {code}"))
    assert outcome() == "expired"
    assert TelegramAccount.objects.count() == 1
    assert "/me/telegram" in fake.texts(CHAT + 1)[0]


def test_the_same_person_pressing_the_link_again_gets_help(member, deliver):
    code = new_code(member)
    deliver(message(text=f"/start {code}"))
    deliver(message(text=f"/start {code}"))
    assert TelegramAccount.objects.filter(user=member).exists()
    assert "/disconnect" in fake.texts(CHAT)[1]


def test_an_old_code_and_a_replaced_code_do_nothing(member):
    first = new_code(member)
    second = new_code(member)
    updates.receive(message(text=f"/start {first}"))
    assert outcome() == "expired"
    LinkCode.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    updates.receive(message(text=f"/start {second}"))
    assert outcome() == "expired"
    assert not TelegramAccount.objects.exists()


def test_a_deactivated_account_cannot_be_connected(member):
    code = new_code(member)
    member.is_active = False
    member.save()
    updates.receive(message(text=f"/start {code}"))
    assert not TelegramAccount.objects.exists()


def test_one_telegram_connects_to_one_account(member, deliver):
    link(member)
    other = make("other@example.com")
    code = new_code(other)
    deliver(message(text=f"/start {code}"))
    assert outcome() == "taken"
    assert "/disconnect" in fake.texts(CHAT)[0]
    deliver(message(text="/disconnect"))
    deliver(message(text=f"/start {code}"))  # the same link is still good
    assert TelegramAccount.objects.get().user == other


def test_a_connected_member_gets_no_second_link(member):
    link(member)
    assert api(member).post(CODE, {"consent": True}, format="json").status_code == 409


def test_two_starts_at_the_same_moment(member, monkeypatch):
    """The unique constraint decides when both passed the check."""
    link(member)
    other = make("other@example.com")
    code = new_code(other)

    class Nobody:
        def exclude(self, **kwargs):
            return self

        def exists(self):
            return False

    real = TelegramAccount.objects.filter
    monkeypatch.setattr(
        TelegramAccount.objects,
        "filter",
        lambda **kw: Nobody() if "tg_user_id" in kw else real(**kw),
    )
    person = linking.Person(id=CHAT, first_name="Priya", username="", language="en")
    assert linking.connect(code, person) == ("taken", None)


def test_a_stranger_is_sent_to_the_website(deliver):
    deliver(message(text="/start"))
    deliver(message(chat=CHAT + 1, text="hi", language_code="hi"))
    assert "Register at" in fake.texts(CHAT)[0]
    assert "पंजीकरण" in fake.texts(CHAT + 1)[0]
    assert not TelegramAccount.objects.exists()


def test_me_says_whether_telegram_is_available(member, settings):
    assert api(member).get("/api/v1/me/").json()["telegram_available"] is True
    settings.TELEGRAM_BOT_TOKEN = ""
    assert api(member).get("/api/v1/me/").json()["telegram_available"] is False
