"""TOTP codes for tests that stay valid for the request (slice 014)."""

import time

import pyotp


def fresh_code(secret: str) -> str:
    """A code that stays valid for the request: near the end of a 30 s window, wait for the next.

    The server checks codes with no tolerance (allauth's default), so a code made just before the
    window turns can be stale by the time it is checked (a rare flake under load).
    """
    if 30 - time.time() % 30 < 2:
        time.sleep(30 - time.time() % 30 + 0.1)
    return pyotp.TOTP(secret).now()
