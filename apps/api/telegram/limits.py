"""How fast we may send (slice 021 research R7): Telegram allows about 30 messages a second in all
and 20 a minute to one group. Counted in the cache, so every worker sees the same numbers."""

from __future__ import annotations

import time

from django.core.cache import cache

A_SECOND = 25
A_MINUTE_IN_A_GROUP = 18
MEMBERS_A_SECOND = 20  # of the 25: posts, replies and answers always find room (022 research R3)


def _take(name: str, limit: int, seconds: int, amount: int) -> float:
    """0.0 when there is room, else how long until the next window."""
    now = time.time()
    window = int(now // seconds)
    key = f"telegram:limit:{name}:{window}"
    cache.add(key, 0, seconds * 2)
    if int(cache.incr(key, amount)) <= limit:
        return 0.0
    return float((window + 1) * seconds - now)


def wait_for_group(tg_chat_id: int, messages: int = 1) -> float:
    return _take(f"group:{tg_chat_id}", A_MINUTE_IN_A_GROUP, 60, messages)


def wait_for_turn(messages: int = 1) -> float:
    return _take("all", A_SECOND, 1, messages)


def wait_for_member() -> float:
    """A message to members takes a place here, then one of `wait_for_turn`."""
    return _take("members", MEMBERS_A_SECOND, 1, 1)
