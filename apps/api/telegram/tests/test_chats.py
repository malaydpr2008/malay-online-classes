"""021 US2: the bot is added, promoted, limited, moved and removed (FR-003 to FR-008)."""

import pytest

from accounts import roles
from telegram import chats, fake, tasks
from telegram.models import Chat, HandledUpdate, Topic

from .groups import GROUP, STAFF_CHAT, bot_in, connected, make_chat, said

pytestmark = pytest.mark.django_db


@pytest.fixture
def staff():
    return connected("staff@example.com", STAFF_CHAT, role=roles.ADMIN)


def outcome() -> tuple[str, str]:
    row = HandledUpdate.objects.latest("pk")
    return row.kind, row.outcome


def test_staff_add_the_bot_and_the_chat_is_there(staff, deliver):
    deliver(bot_in(STAFF_CHAT, title="Class 9", is_forum=True))
    chat = Chat.objects.get()
    assert (chat.title, chat.kind, chat.added_by) == ("Class 9", "supergroup", staff)
    assert chat.is_forum and chats.missing_rights(chat) == []
    assert chat.member_count == 12 and chat.checked_at is not None  # asked Telegram at once
    assert outcome() == ("chat", "ok")


@pytest.mark.parametrize("who", ["stranger", "member"])
def test_anyone_else_adds_it_and_it_leaves_without_a_trace(who, deliver):
    if who == "member":
        connected("member@example.com", STAFF_CHAT)
    deliver(bot_in(STAFF_CHAT))
    assert not Chat.objects.exists()
    assert fake.methods(GROUP) == ["leaveChat"]
    assert outcome() == ("chat", "stranger")


def test_staff_who_left_the_team_cannot_add_it(staff, deliver):
    staff.groups.clear()
    deliver(bot_in(STAFF_CHAT))
    assert not Chat.objects.exists()


def test_the_bot_stays_when_the_chat_became_ours_meanwhile():
    make_chat()
    tasks.leave_chat.run(GROUP)
    assert fake.methods(GROUP) == []


def test_lost_rights_are_followed_whoever_takes_them(deliver):
    chat = make_chat()
    deliver(bot_in(999, rights=["can_invite_users"]))
    chat.refresh_from_db()
    assert chat.rights == ["can_invite_users"]
    assert "pin posts" in chats.missing_rights(chat)


def test_removing_the_bot_closes_the_chat(deliver):
    chat = make_chat(invite_link="https://t.me/+x", join_mode="approval")
    deliver(bot_in(999, status="kicked", rights=[]))
    chat.refresh_from_db()
    assert chat.removed_at is not None
    assert (chat.invite_link, chat.join_mode, chat.rights) == ("", "off", [])
    assert not chats.can_post(chat)
    assert outcome() == ("chat", "left_chat")


def test_a_removed_chat_comes_back_only_through_staff(staff, deliver):
    chat = make_chat()
    chats.mark_removed(chat)
    deliver(bot_in(999))
    chat.refresh_from_db()
    assert chat.removed_at is not None
    deliver(bot_in(STAFF_CHAT))
    chat.refresh_from_db()
    assert chat.removed_at is None and Chat.objects.count() == 1


def test_a_group_that_becomes_a_supergroup_stays_the_same_chat(deliver):
    chat = make_chat(kind="group")
    fake.set_chat(GROUP - 1, title="Moved")
    deliver(said(migrate_to_chat_id=GROUP - 1))
    chat.refresh_from_db()
    assert (chat.tg_chat_id, chat.kind, chat.title) == (GROUP - 1, "supergroup", "Moved")


def test_a_new_title_is_followed(deliver):
    chat = make_chat()
    deliver(said(new_chat_title="Class 10"))
    chat.refresh_from_db()
    assert chat.title == "Class 10"


def test_topics_are_learned_as_they_appear(deliver):
    make_chat(is_forum=True)
    deliver(said(message_thread_id=5, forum_topic_created={"name": "Algebra"}))
    deliver(said(message_thread_id=5, forum_topic_edited={"name": "Algebra I"}))
    deliver(said(message_thread_id=5, forum_topic_closed={}))
    # older than the bot: known from the first message written in it
    start = {"message_id": 6, "forum_topic_created": {"name": "Geometry"}}
    deliver(said(message_thread_id=6, is_topic_message=True, reply_to_message=start, text="hi"))
    found = list(Topic.objects.order_by("thread_id").values_list("thread_id", "name", "closed"))
    assert found == [(5, "Algebra I", True), (6, "Geometry", False)]


def test_the_daily_check_finds_what_the_notices_missed():
    gone, here = make_chat(GROUP), make_chat(GROUP - 1, title="Old")
    fake.fail_next(GROUP, 403, reason="Forbidden: bot was kicked from the group chat")
    fake.set_chat(GROUP - 1, title="New", members=40, rights=["can_pin_messages"])
    tasks.check_chats.run()
    gone.refresh_from_db()
    here.refresh_from_db()
    assert gone.removed_at is not None
    assert (here.title, here.member_count, here.rights) == ("New", 40, ["can_pin_messages"])


def test_an_unreachable_telegram_changes_nothing():
    chat = make_chat()
    fake.fail_next(GROUP, 502)
    assert chats.refresh(chat) is False
    chat.refresh_from_db()
    assert chat.removed_at is None and chat.checked_at is None


def test_a_new_link_kills_the_old_one():
    chat = make_chat()
    chats.set_joining(chat, "approval")
    first = chat.invite_link
    asked = fake.calls(GROUP)[-1]
    assert asked["method"] == "createChatInviteLink" and asked["params"]["creates_join_request"]
    chats.set_joining(chat, "open")
    assert chat.invite_link != first
    assert fake.methods(GROUP)[1:] == ["revokeChatInviteLink", "createChatInviteLink"]
    assert "creates_join_request" not in fake.calls(GROUP)[-1]["params"]
    chats.set_joining(chat, "off")
    chat.refresh_from_db()
    assert (chat.join_mode, chat.invite_link) == ("off", "")


def test_a_link_already_dead_in_telegram_is_replaced():
    chat = make_chat(join_mode="open", invite_link="https://t.me/+old")
    fake.fail_next(GROUP, 400, reason="Bad Request: INVITE_HASH_EXPIRED")
    chats.set_joining(chat, "open")
    assert chat.invite_link not in ("", "https://t.me/+old")


def test_a_channel_needs_the_right_to_post():
    assert not chats.can_post(make_chat(kind="channel", rights=[]))
    assert chats.can_post(make_chat(GROUP - 1, kind="channel", rights=["can_post_messages"]))


def test_the_add_links_open_the_picker_with_the_rights_chosen():
    links = chats.add_links()
    assert links["group"].startswith("https://t.me/MalayOnlineClassesBot?startgroup=")
    assert "pin_messages" in links["group"] and "post_messages" in links["channel"]
