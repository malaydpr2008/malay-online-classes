"""021 US3: who gets into a chat (FR-009 to FR-012, SC-003)."""

import pytest

from profiles.models import ProfileAnswer, ProfileQuestion
from telegram import fake, joining
from telegram.models import (
    Chat,
    HandledUpdate,
    JoinRequest,
    Membership,
    TelegramAccount,
    TelegramSettings,
)

from .conftest import PHONE, api, message
from .groups import GROUP, admin_client, asks, connected, make_chat

pytestmark = pytest.mark.django_db
PERSON = 900_001
LINK = "https://t.me/+class9"
GROUPS = "/api/v1/me/telegram/groups/"
REQUESTS = "/cms-admin/telegram/requests/"


def answer(user, **answers):
    for key, value in answers.items():
        question = ProfileQuestion.objects.get(key=key.replace("_", "-"))
        ProfileAnswer.objects.create(user=user, question=question, choices=value)


def student(tg=PERSON, email="student@example.com", class_=("class-9",), **fields):
    user = connected(email, tg, **fields)
    answer(user, i_am=["student"], **{"class": list(class_)})
    return user


def for_class(*keys, verified=False, tg=GROUP, **fields) -> Chat:
    audience = {"answers": {"class": list(keys)} if keys else {}, "verified": verified}
    values = {"audience": audience, "join_mode": "approval", "invite_link": LINK, **fields}
    return make_chat(tg, **values)


@pytest.mark.parametrize(
    ("given", "wanted", "verified", "fits"),
    [
        (["class-9"], [], False, True),  # no audience: every connected member
        (["class-9"], ["class-9", "class-10"], False, True),
        (["class-8"], ["class-9", "class-10"], False, False),
        (None, ["class-9"], False, False),  # the question isn't answered
        (["class-9"], ["class-9"], True, False),  # no verified phone
    ],
)
def test_the_audience(given, wanted, verified, fits):
    user = connected("m@example.com", PERSON)
    if given:
        answer(user, i_am=["student"], **{"class": given})
    chat = for_class(*wanted, verified=verified)
    assert joining.matches(chat, joining.Viewer.of(user)) is fits


def test_every_question_must_fit_and_hidden_answers_do_not_count():
    user = student()
    chat = for_class("class-9")
    chat.audience["answers"]["state"] = ["rajasthan"]
    assert not joining.matches(chat, joining.Viewer.of(user))
    answer(user, state=["rajasthan"])
    assert joining.matches(chat, joining.Viewer.of(user))
    # no longer a student: the class question is hidden, so its old answer is not used
    ProfileAnswer.objects.filter(user=user, question__key="i-am").update(choices=["teacher"])
    assert not joining.matches(chat, joining.Viewer.of(user))


def test_a_verified_phone_opens_a_chat_that_asks_for_it():
    user = connected("v@example.com", PERSON, phone=PHONE, verified_phone=PHONE)
    chat = for_class(verified=True)
    assert joining.matches(chat, joining.Viewer.of(user))
    assert joining.audience_words(chat) == "phone verified"


def test_the_audience_in_words():
    assert joining.audience_words(make_chat()) == "Every connected member"
    assert "Class 9" in joining.audience_words(for_class("class-9", tg=GROUP - 1))


# ── The bot decides ──────────────────────────────────────────────────────────────────────────


def test_a_member_the_chat_is_for_gets_in(deliver):
    user, chat = student(), for_class("class-9")
    deliver(asks(PERSON))
    assert fake.methods(GROUP) == ["approveChatJoinRequest"]
    assert JoinRequest.objects.get().state == "approved"
    assert Membership.objects.get(chat=chat, user=user).state == "in"
    assert fake.texts(PERSON) == [f"You're in: {chat.title}."]


def test_a_stranger_is_told_where_to_register_and_leaves_no_trace(deliver):
    for_class("class-9")
    deliver(asks(PERSON, language="hi"))
    assert fake.methods(GROUP) == ["declineChatJoinRequest"]
    assert "/hi/auth/signup" in fake.texts(PERSON)[0]
    assert not JoinRequest.objects.exists() and not Membership.objects.exists()
    row = HandledUpdate.objects.get()
    assert (row.kind, row.outcome) == ("join_request", "declined")


def test_a_stranger_who_cannot_be_written_to_is_still_declined(deliver):
    for_class("class-9")
    fake.fail_next(PERSON, 403)
    deliver(asks(PERSON))
    assert fake.methods(GROUP) == ["declineChatJoinRequest"]


def test_another_member_waits_for_staff(deliver):
    student(class_=("class-8",))
    for_class("class-9")
    deliver(asks(PERSON))
    deliver(asks(PERSON))  # asked twice: one row
    assert fake.methods(GROUP) == []
    assert JoinRequest.objects.get().state == "waiting"
    assert "Our team will look" in fake.texts(PERSON)[0]


def test_telegram_out_of_reach_leaves_the_request_to_staff(deliver):
    student()
    for_class("class-9")
    fake.fail_next(GROUP, 502, 502, 502, 502)
    deliver(asks(PERSON))
    assert JoinRequest.objects.get().state == "waiting"
    assert fake.texts(PERSON) == []


def test_requests_for_other_chats_are_ignored(deliver):
    student()
    make_chat(join_mode="open", invite_link=LINK)
    deliver(asks(PERSON))
    deliver(asks(PERSON, chat=GROUP - 9))
    assert not JoinRequest.objects.exists()


# ── Staff decide ─────────────────────────────────────────────────────────────────────────────


@pytest.fixture
def waiting(deliver):
    student(class_=("class-8",))
    for_class("class-9")
    deliver(asks(PERSON))
    return JoinRequest.objects.get()


@pytest.mark.parametrize("choice", ["approve", "decline"])
def test_staff_decide(waiting, choice, django_capture_on_commit_callbacks):
    admin = admin_client()
    assert "Priya Sharma" in admin.get(REQUESTS).content.decode()
    with django_capture_on_commit_callbacks(execute=True):
        admin.post(REQUESTS, {"action": choice, "request": waiting.pk})
    waiting.refresh_from_db()
    assert waiting.decided_by is not None and waiting.decided_at is not None
    assert waiting.state == ("approved" if choice == "approve" else "declined")
    assert fake.methods(GROUP) == [f"{choice}ChatJoinRequest"]
    assert len(fake.texts(PERSON)) == (2 if choice == "approve" else 1)
    assert "Nobody is waiting" in admin.get(REQUESTS).content.decode()


def test_a_request_taken_back_is_gone(waiting):
    fake.fail_next(GROUP, 400, reason="Bad Request: HIDE_REQUESTER_MISSING")
    answer_ = admin_client().post(
        REQUESTS, {"action": "approve", "request": waiting.pk}, follow=True
    )
    waiting.refresh_from_db()
    assert waiting.state == "gone" and "took the request back" in answer_.content.decode()
    assert not Membership.objects.exists()


def test_a_refusal_keeps_the_request_waiting(waiting):
    fake.fail_next(GROUP, 400, reason="Bad Request: not enough rights")
    admin_client().post(REQUESTS, {"action": "approve", "request": waiting.pk})
    waiting.refresh_from_db()
    assert waiting.state == "waiting"


# ── Where members find their groups ──────────────────────────────────────────────────────────


@pytest.fixture
def opened():
    TelegramSettings.objects.update_or_create(defaults={"open_to_members": True})


def titles(user) -> list[tuple[str, str]]:
    return [(row["title"], row["state"]) for row in api(user).get(GROUPS).json()]


def test_the_website_lists_the_groups_for_me(opened, deliver):
    user = student()
    for_class("class-9", title="Class 9")
    for_class("class-10", tg=GROUP - 1, title="Class 10")
    make_chat(GROUP - 2, title="No link")
    make_chat(GROUP - 3, title="News", kind="channel", join_mode="open", invite_link=LINK)
    assert titles(user) == [("Class 9", "none"), ("News", "none")]
    row = api(user).get(GROUPS).json()[1]
    assert row == {
        "title": "News", "kind": "channel", "joining": "open", "state": "none", "url": LINK,
    }  # fmt: skip
    deliver(asks(PERSON))
    assert titles(user) == [("Class 9", "in"), ("News", "none")]


def test_someone_staff_removed_no_longer_sees_the_group(opened):
    user, chat = student(), for_class("class-9")
    Membership.objects.create(chat=chat, user=user, state="removed")
    assert titles(user) == []


def test_without_telegram_there_is_nothing(opened):
    user = student()
    for_class("class-9")
    TelegramAccount.objects.all().delete()
    assert titles(user) == []


def test_members_get_404_while_telegram_is_staff_only():
    user = connected("m@example.com", PERSON)
    TelegramAccount.objects.all().delete()
    assert api(user).get(GROUPS).status_code == 404
    assert api(None).get(GROUPS).status_code in (401, 403)


def test_the_bot_lists_them_too(deliver):
    student()
    deliver(message(PERSON, text="/groups"))
    for_class("class-9", title="Class 9")
    deliver(message(PERSON, text="/groups"))
    none, some = fake.texts(PERSON)
    assert "no groups for you yet" in none
    assert f"• Class 9: {LINK}" in some
