"""021 FR-017: how fast we send, and Telegram's refusals in plain words."""

import pytest

from telegram import limits, reasons
from telegram.client import Blocked, Outage, Refused, RetryAfter


@pytest.fixture
def clock(monkeypatch):
    now = {"time": 1_800_000_000.0}
    monkeypatch.setattr(limits.time, "time", lambda: now["time"])
    return now


def test_one_group_gets_at_most_18_messages_a_minute(clock):
    assert [limits.wait_for_group(-1) for _ in range(18)] == [0.0] * 18
    wait = limits.wait_for_group(-1)
    assert 0 < wait <= 60
    assert limits.wait_for_group(-2) == 0.0  # another group has its own count
    clock["time"] += wait
    assert limits.wait_for_group(-1) == 0.0


def test_an_album_counts_each_photo(clock):
    assert limits.wait_for_group(-1, 10) == 0.0
    assert limits.wait_for_group(-1, 10) > 0


def test_all_chats_together_get_25_a_second(clock):
    assert [limits.wait_for_turn() for _ in range(25)] == [0.0] * 25
    assert 0 < limits.wait_for_turn() <= 1


def test_members_get_20_a_second_and_leave_room_for_posts(clock):
    def to_a_member() -> float:
        return limits.wait_for_member() or limits.wait_for_turn()

    assert [to_a_member() for _ in range(20)] == [0.0] * 20
    assert 0 < to_a_member() <= 1
    assert [limits.wait_for_turn() for _ in range(5)] == [0.0] * 5  # posts and answers
    assert limits.wait_for_turn() > 0


def refused(reason: str, kind=Refused):
    error = Refused("sendMessage", 400) if kind is Refused else Blocked("sendMessage: blocked")
    error.reason = reason
    return error


@pytest.mark.parametrize(
    ("error", "words"),
    [
        (refused("Forbidden: bot was kicked from the supergroup chat", Blocked), "Add it again"),
        (refused("Bad Request: chat not found"), "Add it again"),
        (refused("Bad Request: not enough rights to send text messages"), "isn't allowed"),
        (refused("Bad Request: TOPIC_CLOSED"), "topic is closed"),
        (refused("Bad Request: something new"), "Telegram refused: something new"),
        (refused(""), "Telegram refused."),
        (RetryAfter("sendMessage", 40), "40 seconds"),
        (Outage("x", maybe_done=True), "Look in the chat"),
        (Outage("x"), "can't be reached"),
    ],
)
def test_refusals_say_what_to_do(error, words):
    assert words in reasons.plain(error)
