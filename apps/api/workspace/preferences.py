"""Per-staff workspace preferences, kept in Wagtail's own `UserProfile.dismissibles` (research R3).

Anyone signed in to the admin can write any key there through Wagtail's endpoint, so values are
validated when read, never trusted.
"""

from __future__ import annotations

from typing import Any

from wagtail.users.models import UserProfile

from . import periods

PERIOD = "workspace-period"
CHECKLIST = "workspace-checklist"
DISMISSED, DONE = "dismissed", "done"


def _stored(user: Any) -> dict[str, Any]:
    profile = getattr(user, "wagtail_userprofile", None)
    return profile.dismissibles if profile else {}


def _store(user: Any, key: str, value: Any) -> None:
    # the same instance that `_stored` reads, so a write is seen later in the same request
    profile = getattr(user, "wagtail_userprofile", None) or UserProfile.get_for_user(user)
    if value is None:
        profile.dismissibles.pop(key, None)
    else:
        profile.dismissibles[key] = value
    profile.save(update_fields=["dismissibles"])


def period_key(user: Any) -> str:
    return periods.clean_key(_stored(user).get(PERIOD)) or str(periods.DEFAULT)


def remember_period(user: Any, key: str) -> None:
    if _stored(user).get(PERIOD) != key:
        _store(user, PERIOD, key)


def checklist_state(user: Any) -> str:
    """Empty (show it), "dismissed" (hidden by this staff member) or "done" (all-set was shown)."""
    value = _stored(user).get(CHECKLIST)
    if value == DONE:
        return DONE
    # Wagtail's dismiss button stores `true`; our own writes store the words
    return DISMISSED if value in (True, DISMISSED) else ""


def set_checklist(user: Any, state: str) -> None:
    _store(user, CHECKLIST, state or None)
