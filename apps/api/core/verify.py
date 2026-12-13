"""The public "real or not" check of printed papers (slice 026, research R3).

`/check/{code}` belongs to no single app. Each app that prints papers registers one lookup at
start; the institute service's documents (formerly Vidya Setu) now, the certification system
later. A lookup answers the five public facts of a code it knows, or None. Codes of all lookups
use the same alphabet, so typed codes are read the same way.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

Lookup = Callable[[str], dict[str, Any] | None]
_lookups: list[Lookup] = []


def register(lookup: Lookup) -> None:
    if lookup not in _lookups:
        _lookups.append(lookup)


def plain(typed: str) -> str:
    """As it is compared: people type small letters, spaces and the dash."""
    return re.sub(r"[\s-]", "", typed).upper()[:20]


def check(typed: str) -> dict[str, Any] | None:
    code = plain(typed)
    if not code.isalnum():
        return None
    for lookup in _lookups:
        found = lookup(code)
        if found is not None:
            return found
    return None
