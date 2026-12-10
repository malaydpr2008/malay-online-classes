"""022 US1: everybody's tap counts once; of visitors only a code is kept (FR-006 to FR-009, D11)."""

from datetime import timedelta
from typing import Any

import pytest
from django.utils import timezone

from telegram import answers, events, fake, tasks, updates
from telegram.models import Event, EventAnswer, HandledUpdate, TelegramSettings

from .conftest import link, make, post
from .groups import GROUP, connected, make_chat, make_event, taps

pytestmark = pytest.mark.django_db


@pytest.fixture
def announced(django_capture_on_commit_callbacks):
    def run(*chosen, **fields) -> Event:
        event = make_event(*(chosen or [make_chat()]), **fields)
        with django_capture_on_commit_callbacks(execute=True):
            events.announce(event)
        return Event.objects.get(pk=event.pk)

    return run


@pytest.fixture
def tap(django_capture_on_commit_callbacks):
    def run(event: Event, letter: str, person: int, language: str = "en") -> str:
        with django_capture_on_commit_callbacks(execute=True):
            answer: Any = updates.receive(taps(event, letter, person, language))
        assert answer["method"] == "answerCallbackQuery"
        assert answer["callback_query_id"] == f"q{person}"
        assert len(answer.get("text", "")) <= 200
        event.refresh_from_db()
        return answer.get("text", "")

    return run


def on_buttons(chat: int = GROUP) -> list[str]:
    markup = fake.calls(chat)[-1]["params"]["reply_markup"]
    return [button["text"] for button in markup["inline_keyboard"][0]]


def test_a_tap_is_noted_and_the_numbers_follow_in_every_chat(announced, tap):
    event = announced(make_chat(), make_chat(GROUP - 1))
    assert on_buttons() == ["✅ Going", "🤔 Maybe", "❌ Can't"]
    assert tap(event, "g", 1) == "You're going. See you there!"
    assert event.numbers == [1, 0, 0]
    for chat in (GROUP, GROUP - 1):
        assert fake.calls(chat)[-1]["method"] == "editMessageReplyMarkup"
        assert on_buttons(chat)[0] == "✅ Going · 1"


def test_the_last_answer_counts(announced, tap):
    event = announced()
    tap(event, "g", 1)
    assert tap(event, "n", 1) == "Noted: you can't come."
    tap(event, "m", 2)
    assert event.numbers == [0, 1, 1] and EventAnswer.objects.count() == 2


def test_the_same_tap_again_changes_nothing_in_the_chat(announced, tap):
    event = announced()
    tap(event, "g", 1)
    before = len(fake.calls(GROUP))
    tap(event, "g", 1)
    assert len(fake.calls(GROUP)) == before


def test_a_visitor_leaves_nothing_to_read_back(announced, tap):
    event = announced()
    tap(event, "g", 987654321)
    row = EventAnswer.objects.get()
    assert row.user is None and len(row.person) == 64
    kept = str([list(model.objects.values()) for model in (EventAnswer, HandledUpdate, Event)])
    assert "987654321" not in kept and "Secret Name" not in kept


def test_visitors_hear_how_to_register_only_once_members_may_connect(announced, tap):
    event = announced()
    assert "Register" not in tap(event, "g", 1)
    TelegramSettings.objects.update_or_create(defaults={"open_to_members": True})
    assert "Register on our website" in tap(event, "g", 1)
    assert "पंजीकरण" in tap(event, "g", 1, "hi")
    connected("known@example.com", 2)
    assert "Register" not in tap(event, "g", 2)


def test_a_member_is_known_by_name(announced, tap):
    event = announced()
    user = connected("asha@example.com", 5, full_name="Asha", preferred_language="hi")
    assert tap(event, "g", 5) == "आपका आना नोट हो गया। मिलते हैं!"
    tap(event, "g", 6)
    going = events.answered(event)[0]
    assert (going.label, going.number, going.people, going.others) == ("Going", 2, [user], 1)


def test_who_connects_later_keeps_the_answer(announced, tap):
    event = announced()
    user = make("later@example.com", is_staff=True)
    tap(event, "g", 44)
    link(user, chat=44)
    assert EventAnswer.objects.get().user == user
    tap(event, "m", 44)
    assert event.numbers == [0, 1, 0]


@pytest.mark.parametrize(
    ("changes", "words", "outcome"),
    [
        ({"starts_at": timezone.now() - timedelta(minutes=1)}, "already started", "too_late"),
        ({"status": "cancelled"}, "was cancelled", "too_late"),
        ({"status": "draft"}, "only a preview", "ok"),
        ({"status": "deleted"}, "", "unknown_event"),
    ],
)
def test_too_late_or_too_early(announced, tap, changes, words, outcome):
    event = announced()
    Event.objects.filter(pk=event.pk).update(**changes)
    said = tap(event, "g", 1)
    assert (words in said) if words else said == ""
    assert not EventAnswer.objects.exists()
    assert HandledUpdate.objects.latest("pk").outcome == outcome


@pytest.mark.parametrize("data", ["", "x", "e:1:z", "e:999999:g", "e:1:g:more", None])
def test_other_buttons_only_stop_waiting(data):
    update = taps(make_event(), "g", 1)
    update["callback_query"]["data"] = data
    assert updates.receive(update) == {"method": "answerCallbackQuery", "callback_query_id": "q1"}


def test_telegram_gets_the_answer_in_the_same_request(announced):
    event = announced()
    update = taps(event, "g", 1)
    response = post(update)
    assert response.status_code == 200 and response.json()["text"].startswith("You're going")
    assert post(update).content == b""  # the same update again


def test_200_taps_of_100_people(announced, monkeypatch, django_capture_on_commit_callbacks):
    """SC-003, with the numbers put up only every few seconds."""
    event, queued = announced(), []
    monkeypatch.setattr(
        tasks.refresh_numbers, "apply_async", lambda args, **options: queued.append(options)
    )
    with django_capture_on_commit_callbacks(execute=True):
        for person in range(1, 101):
            updates.receive(taps(event, "g", person))
            updates.receive(taps(event, "gmn"[person % 3], person))
    assert len(queued) == 1 and 5 <= queued[0]["countdown"] <= 10
    assert answers.refresh(event.pk) is None
    event.refresh_from_db()
    counted = [
        event.answers.filter(answer=name).count() for name in ("going", "maybe", "not_going")
    ]
    assert event.numbers == counted == [33, 34, 33]
    assert on_buttons() == ["✅ Going · 33", "🤔 Maybe · 34", "❌ Can't · 33"]
    assert len(fake.calls(GROUP)) == 2
    with django_capture_on_commit_callbacks(execute=True):
        updates.receive(taps(event, "g", 500))  # a tap after that queues the next round
    assert len(queued) == 2 and queued[1]["countdown"] == 10


def test_a_full_group_gets_the_numbers_when_there_is_room(announced, monkeypatch):
    event = announced()
    monkeypatch.setattr(answers.limits, "wait_for_group", lambda chat: 20.0)
    event.answers.create(person="x", answer="going")
    assert answers.refresh(event.pk) == 20.0
    assert fake.methods(GROUP) == ["sendMessage"]
    monkeypatch.setattr(answers.limits, "wait_for_group", lambda chat: 0.0)
    assert answers.refresh(event.pk) is None
    assert on_buttons()[0] == "✅ Going · 1"


def test_a_message_that_is_gone_is_not_asked_for_ever(announced, tap):
    event = announced()
    fake.fail_next(GROUP, 400, reason="Bad Request: message to edit not found")
    tap(event, "g", 1)
    assert event.numbers == [1, 0, 0]
    assert answers.refresh(event.pk) is None
    assert fake.methods(GROUP) == ["sendMessage"]


def test_the_totals_stay_when_the_answers_are_old(announced, tap):
    event = announced()
    user = connected("asha@example.com", 5)
    tap(event, "g", 5)
    tap(event, "g", 6)
    Event.objects.update(starts_at=timezone.now() - timedelta(days=31))
    assert tasks.purge.run() == 1
    assert EventAnswer.objects.get().user == user
    answers.refresh(event.pk)
    event.refresh_from_db()
    assert event.numbers == [2, 0, 0]
    found = events.answered(event)[0]
    assert (found.number, found.people, found.others) == (2, [user], 1)
    Event.objects.update(starts_at=timezone.now() - timedelta(days=91))
    tasks.purge.run()
    assert not EventAnswer.objects.exists()
