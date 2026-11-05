"""Who may moderate what (contracts/permissions.md, research R9). The queue's own policy is in
`wagtail_hooks.py`; this covers the on-site actions: moderators everywhere, instructors on their
own courses, both under the staff 2FA policy."""

from __future__ import annotations

from typing import Any

from accounts.policy import staff_admin_allowed

from . import errors
from .selectors import MODERATE, instructors_of
from .targets import Target


def is_moderator(user: Any) -> bool:
    return bool(user.is_authenticated and user.has_perm(MODERATE))


def require_staff_action(request: Any, target: Target) -> None:
    user = request.user
    if not (is_moderator(user) or user.pk in instructors_of(target.course)):
        raise errors.forbidden()
    if not staff_admin_allowed(request).allowed:
        raise errors.staff_2fa_required()
