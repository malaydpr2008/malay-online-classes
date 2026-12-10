"""022 US1: announcing, reminding, changing, cancelling, deleting (FR-010 to FR-013, SC-004)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from telegram import events, fake, posts, tasks
from telegram.models import Event, EventAnswer, Post, TelegramAccount

from .groups import GROUP, connected, image, make_chat, make_event

pytestmark = pytest.mark.django_db


@pytest.fixture
def beat(django_capture_on_commit_callbacks):
    """The minute beat, `hours` before the event starts."""

    def run(event: Event, hours: float | None = None) -> Event:
        if hours is not None:
            Event.objects.filter(pk=event.pk).update(
                starts_at=timezone.now() + timedelta(hours=hours)
            )
        with django_capture_on_commit_callbacks(execute=True):
            tasks.due.run()
        return Event.objects.get(pk=event.pk)

    return run


@pytest.fixture
def act(django_capture_on_commit_callbacks):
    def run(event: Event, action, **options) -> Event:
        with django_capture_on_commit_callbacks(execute=True):
            action(event, **options)
        return Event.objects.get(pk=event.pk)

    return run


def announced(act, days_ago: float = 3, **fields) -> Event:
    event = act(make_event(make_chat(), **fields), events.announce)
    Event.objects.filter(pk=event.pk).update(announced_at=timezone.now() - timedelta(days=days_ago))
    return Event.objects.get(pk=event.pk)


def said(chat: int = GROUP) -> list[str]:
    """The first line of everything sent there."""
    return [
        call["params"]["text"].split("\n")[0]
        for call in fake.calls(chat)
        if call["method"] == "sendMessage"
    ]


def test_the_announcement_goes_once(act):
    event = act(make_event(make_chat()), events.announce)
    assert event.status == "announced" and event.announced_at is not None
    assert said() == ["<b>Doubt session</b>"]
    with pytest.raises(posts.NotNow, match="already announced"):
        events.announce(event)


def test_at_a_time(act, beat):
    event = make_event(make_chat())
    with pytest.raises(posts.NotNow, match="has passed"):
        events.schedule(event, timezone.now())
    with pytest.raises(posts.NotNow, match="after the event starts"):
        events.schedule(event, event.starts_at)
    events.schedule(event, timezone.now() + timedelta(hours=1))
    assert beat(event).status == "scheduled" and said() == []
    events.unschedule(event)
    events.schedule(event, timezone.now() + timedelta(hours=1))
    Event.objects.update(announce_at=timezone.now())
    assert beat(event).status == "announced" and len(said()) == 1
    assert beat(event).status == "announced" and len(said()) == 1


def test_an_announcement_that_comes_too_late_stays_a_draft(beat):
    event = make_event(make_chat(), hours=-1, status="scheduled", announce_at=timezone.now())
    assert beat(event).status == "draft" and said() == []


def test_each_reminder_goes_once_at_its_time(act, beat):
    event = announced(act)
    beat(event, 24.1)
    assert len(said()) == 1
    for _ in range(3):
        beat(event, 23.99)
    assert said()[1:] == ["⏰ Reminder: tomorrow"]
    beat(event, 1.1)
    assert len(said()) == 2
    for _ in range(3):
        beat(event, 0.99)
    assert said()[2:] == ["⏰ Starting in one hour"]
    beat(event, -0.01)
    assert len(said()) == 3
    buttons = fake.calls(GROUP)[-1]["params"]["reply_markup"]["inline_keyboard"][0]
    assert len(buttons) == 3


def test_a_reminder_from_before_the_announcement_is_left_out(act, beat):
    event = act(make_event(make_chat(), hours=5), events.announce)
    beat(event)
    assert len(said()) == 1
    assert [r.state for r in events.reminders(event)] == ["too_late", "waiting"]
    Event.objects.update(announced_at=timezone.now() - timedelta(hours=4.5))
    beat(event, 0.9)
    assert len(said()) == 2


def test_after_the_server_was_off_only_the_latest_goes(act, beat):
    event = announced(act)
    beat(event, 0.5)
    assert len(said()) == 2 and said()[1].startswith("⏰ Reminder: to")
    states = {reminder.label: reminder.state for reminder in events.reminders(event)}
    assert states["An hour before"] == "sent"


@pytest.mark.parametrize("flags", [{"remind_1d": False}, {"remind_1h": False}])
def test_reminders_can_be_switched_off(act, beat, flags):
    event = announced(act, **flags)
    beat(event, 23.99)
    beat(event, 0.9)
    assert len(said()) == 2


def test_the_last_reminder_also_goes_to_those_who_may_come(act, beat):
    event = announced(act)
    for number, answer in enumerate(("going", "maybe", "not_going", "going")):
        user = connected(f"p{number}@example.com", 50 + number)
        event.answers.create(person=str(number), user=user, answer=answer)
    event.answers.create(person="visitor", answer="going")
    TelegramAccount.objects.filter(tg_user_id=53).update(updates_off_at=timezone.now())
    beat(event, 23.99)
    assert said(50) == []
    beat(event, 0.99)
    beat(event, 0.9)
    assert said(50) == said(51) == ["⏰ Starting in one hour"]
    assert said(52) == said(53) == []
    assert posts.this_week() == 0  # doesn't count as a message of staff (FR-011)


def test_without_the_tick_nobody_is_reminded_themselves(act, beat):
    event = announced(act, tell_people=False)
    event.answers.create(person="1", user=connected("a@example.com", 50), answer="going")
    beat(event, 0.9)
    assert said(50) == [] and len(said()) == 2


def test_somebody_who_answers_after_the_reminder_gets_none(act, beat):
    event = announced(act)
    beat(event, 0.9)
    event.answers.create(person="1", user=connected("a@example.com", 50), answer="going")
    beat(event, 0.8)
    assert said(50) == []


def test_a_new_time_corrects_the_chats_and_moves_the_reminders(act, beat):
    event = announced(act)
    beat(event, 23.99)
    Event.objects.update(starts_at=timezone.now() + timedelta(days=5), place="Room 2")
    act(Event.objects.get(), events.corrected)
    edits = [c["params"] for c in fake.calls(GROUP) if c["method"] == "editMessageText"]
    assert len(edits) == 2 and all("Room 2" in edit["text"] for edit in edits)
    assert edits[1]["text"].startswith("✏️ Changed")  # the reminder for the old time
    beat(event, 23.99)
    assert said()[1:] == ["⏰ Reminder: tomorrow"] * 2


def test_a_notice_of_the_change(act):
    event = announced(act)
    event.answers.create(person="1", user=connected("a@example.com", 50), answer="maybe")
    act(event, events.notice)
    act(event, events.notice)
    assert said()[1:] == said(50) == ["✏️ Changed"] * 2


def test_cancelling(act, beat):
    event = announced(act)
    event.answers.create(person="1", user=connected("a@example.com", 50), answer="going")
    event = act(event, events.cancel)
    assert event.status == "cancelled"
    edit = next(c["params"] for c in fake.calls(GROUP) if c["method"] == "editMessageText")
    assert edit["text"].startswith("❌ Cancelled")
    assert edit["reply_markup"] == {"inline_keyboard": []}
    assert said()[1:] == said(50) == ["❌ Cancelled"]
    beat(event, 0.9)
    assert len(said()) == 2
    with pytest.raises(posts.NotNow):
        events.cancel(event)


def test_cancelling_without_telling(act):
    event = act(announced(act), events.cancel, tell=False)
    assert event.status == "cancelled" and len(said()) == 1


def test_after_the_start_there_is_nothing_to_cancel(act):
    event = announced(act)
    Event.objects.update(starts_at=timezone.now())
    for action in (events.cancel, events.notice):
        with pytest.raises(posts.NotNow, match="already started"):
            action(event)


def test_while_it_goes_out_it_cannot_be_changed(act):
    event = announced(act)
    Post.objects.update(status="sending")
    for action in (events.cancel, events.notice, events.delete):
        with pytest.raises(posts.NotNow, match="going out right now"):
            action(event)


def test_deleting_everywhere(act, beat):
    event = announced(act)
    event.answers.create(person="1", user=connected("a@example.com", 50), answer="going")
    beat(event, 0.9)
    event = act(event, events.delete)
    assert event.status == "deleted" and not EventAnswer.objects.exists()
    assert fake.methods(GROUP)[-2:] == ["deleteMessages"] * 2
    assert fake.methods(50)[-1] == "deleteMessages"
    assert not events.left_in_chats(event)
    assert set(Post.objects.values_list("status", flat=True)) == {"deleted"}


def test_what_cannot_be_announced():
    with pytest.raises(posts.NotNow, match="at least one chat"):
        events.announce(make_event())
    with pytest.raises(posts.NotNow, match="time has passed"):
        events.announce(make_event(make_chat(), hours=-1))


def test_the_authors_own_look(act):
    user = connected("me@example.com", 70)
    event = act(make_event(make_chat()), events.show_me, user=user)
    assert said(70) == ["<b>Doubt session</b>"] and said() == []
    assert event.status == "draft" and not Post.objects.exists()


def test_the_picture_goes_with_the_announcement_only(act, beat, settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)
    event = announced(act, image=image())
    assert fake.methods(GROUP) == ["sendPhoto"]
    beat(event, 0.9)
    act(event, events.corrected)
    assert fake.methods(GROUP)[1] == "sendMessage"
    assert "editMessageCaption" in fake.methods(GROUP)
