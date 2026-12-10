"""021 US2: Telegram → Chats and one chat's page (contracts/workspace.md)."""

import pytest
from auditlog.models import LogEntry
from django.contrib.auth import get_user_model
from django.utils import timezone

from telegram import fake
from telegram.models import Chat, TelegramAccount

from .groups import ADMIN, GROUP, STAFF_CHAT, admin_client, make_chat, make_topic

pytestmark = pytest.mark.django_db
LIST = "/cms-admin/telegram/chats/"


@pytest.fixture
def admin():
    return admin_client()


def page(client, chat=None) -> str:
    response = client.get(f"{LIST}{chat.pk}/" if chat else LIST)
    assert response.status_code == 200
    return response.content.decode()


def act(client, chat, **form) -> str:
    response = client.post(f"{LIST}{chat.pk}/", form, follow=True)
    assert response.status_code == 200
    chat.refresh_from_db()
    return response.content.decode()


def test_staff_connect_their_own_telegram_before_adding_a_chat(admin):
    html = page(admin)
    assert 'data-testid="telegram-connect-first"' in html and "startgroup" not in html
    user = get_user_model().objects.get(email=ADMIN)
    TelegramAccount.objects.create(user=user, tg_user_id=STAFF_CHAT)
    html = page(admin)
    assert "startgroup" in html and "startchannel" in html
    assert 'data-testid="telegram-no-chats"' in html


def test_the_list_says_how_each_chat_is(admin):
    make_chat(title="Ready group")
    make_chat(GROUP - 1, title="Needs rights", rights=[])
    make_chat(GROUP - 2, title="Old one", removed_at=timezone.now())
    html = page(admin)
    for words in ("Ready group", "4 rights missing", "The bot was removed"):
        assert words in html


def test_the_page_names_the_missing_rights(admin):
    html = page(admin, make_chat(rights=["can_invite_users"]))
    assert "pin posts" in html and "make join links" not in html
    assert 'data-testid="chat-ready"' in page(admin, make_chat(GROUP - 1))


def test_check_now_asks_telegram(admin):
    chat = make_chat()
    fake.set_chat(GROUP, title="Renamed", members=31)
    assert "Checked with Telegram" in act(admin, chat, action="check")
    assert (chat.title, chat.member_count) == ("Renamed", 31)
    fake.fail_next(GROUP, 502)
    assert "be reached right now" in act(admin, chat, action="check")


def test_the_audience_is_saved_and_only_known_answers_count(admin):
    chat = make_chat()
    form = {"action": "audience", "a_class": ["class-9", "made-up"], "verified": "1"}
    html = act(admin, chat, **form)
    assert chat.audience == {"answers": {"class": ["class-9"]}, "verified": True}
    assert "Class 9 · phone verified" in html
    act(admin, chat, action="audience")
    assert chat.audience == {"answers": {}, "verified": False}


def test_the_way_in(admin):
    chat = make_chat()
    html = act(admin, chat, action="joining", mode="approval")
    assert chat.join_mode == "approval" and chat.invite_link in html
    first = chat.invite_link
    act(admin, chat, action="new_link")
    assert chat.join_mode == "approval" and chat.invite_link != first
    fake.fail_next(GROUP, 400, reason="Bad Request: not enough rights to manage chat invite link")
    assert "allowed to do this here" in act(admin, chat, action="new_link")
    assert admin.post(f"{LIST}{chat.pk}/", {"action": "joining", "mode": "x"}).status_code == 404


def test_topics_only_where_the_group_has_them(admin):
    assert "New topic" not in page(admin, make_chat(GROUP - 1))
    chat = make_chat(is_forum=True)
    make_topic(chat, "Algebra")
    html = act(admin, chat, action="topic", name=" Geometry ")
    assert "Algebra" in html and "Geometry" in html
    assert chat.topics.filter(name="Geometry").exists()
    assert "Write the topic" in act(admin, chat, action="topic", name=" ")


def test_leaving(admin):
    chat = make_chat()
    html = act(admin, chat, action="leave")
    assert fake.methods(GROUP) == ["leaveChat"]
    assert chat.removed_at is not None and 'data-testid="chat-removed"' in html
    act(admin, chat, action="joining", mode="open")  # nothing more can be done with it
    assert chat.join_mode == "off"


def test_changes_are_in_the_audit_log(admin):
    chat = make_chat()
    act(admin, chat, action="audience", verified="1")
    entry = LogEntry.objects.get_for_model(Chat).first()
    assert entry is not None and entry.actor.email == ADMIN
    assert "audience" in entry.changes
