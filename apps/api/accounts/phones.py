"""Phone numbers as people type them, stored in international form (slice 019 research R3).

Nearly every member is in India and writes a mobile number the Indian way: `9876543210`,
`098765 43210`, `91 98765-43210`. Those become `+919876543210`. Anyone else types `+` and their
country code. The result still has to pass `e164_validator`; nothing is guessed beyond these rules,
and a number that fits none of them is returned as typed (cleaned of spacing) for the validator
to refuse with its message.
"""

from __future__ import annotations

import re

_SPACING = re.compile(r"[\s\-.()/]")
_INDIAN_MOBILE = re.compile(r"[6-9]\d{9}")


def normalize(raw: str) -> str:
    """`raw` as E.164 where the Indian rules apply; empty stays empty (the phone is optional)."""
    number = _SPACING.sub("", raw or "")
    if not number:
        return ""
    if number.startswith("+"):
        return number
    if number.startswith("00") and len(number) > 2:
        return f"+{number[2:]}"
    if _INDIAN_MOBILE.fullmatch(number):
        return f"+91{number}"
    if number.startswith("0") and _INDIAN_MOBILE.fullmatch(number[1:]):
        return f"+91{number[1:]}"
    if number.startswith("91") and _INDIAN_MOBILE.fullmatch(number[2:]):
        return f"+{number}"
    return number
