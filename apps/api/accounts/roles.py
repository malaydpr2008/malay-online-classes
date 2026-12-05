"""Roles (Django groups) and their invariants — specs/001-accounts-auth/contracts/roles.md."""

from __future__ import annotations

from typing import TYPE_CHECKING

from django.contrib.auth.models import Group

if TYPE_CHECKING:
    from .models import User

SUPER_ADMIN = "Super Admin"
ADMIN = "Admin"
CONTENT_EDITOR = "Content Editor"
REVIEWER = "Reviewer"
INSTRUCTOR = "Instructor"
WRITER = "Writer"  # slice 018: blog articles only
FRONT_DESK = "Front Desk"
ACCOUNTANT = "Accountant"
TEACHER = "Teacher"
STUDENT = "Student"

ALL_ROLES = [
    SUPER_ADMIN,
    ADMIN,
    CONTENT_EDITOR,
    REVIEWER,
    INSTRUCTOR,
    WRITER,
    FRONT_DESK,
    ACCOUNTANT,
    TEACHER,
    STUDENT,
]
NON_STAFF_ROLES = {STUDENT}


class RoleError(Exception):
    """A role change that the rules forbid (shown to the admin as a validation error)."""


def role_names(user: User) -> list[str]:
    return sorted(user.groups.values_list("name", flat=True))


def holds_staff_role(user: User) -> bool:
    return user.groups.exclude(name__in=NON_STAFF_ROLES).exists()


def can_assign(actor: User, group: Group) -> bool:
    """Only superusers manage Super Admin; Admins (and superusers) manage every other role."""
    if not (actor.is_authenticated and actor.is_active):
        return False
    if group.name == SUPER_ADMIN:
        return actor.is_superuser
    return actor.is_superuser or actor.groups.filter(name=ADMIN).exists()


def sync_flags(user: User) -> None:
    """Keep is_superuser (⇔ Super Admin) and is_staff (any staff role) consistent with groups."""
    is_super = user.groups.filter(name=SUPER_ADMIN).exists()
    is_staff = is_super or holds_staff_role(user)
    if (user.is_superuser, user.is_staff) != (is_super, is_staff):
        user.is_superuser, user.is_staff = is_super, is_staff
        user.save(update_fields=["is_superuser", "is_staff"])


def ensure_not_last_super_admin(user: User) -> None:
    from .models import User as UserModel

    others = (
        UserModel.objects.filter(groups__name=SUPER_ADMIN, is_active=True)
        .exclude(pk=user.pk)
        .exists()
    )
    if not others:
        raise RoleError("The last active Super Admin cannot lose the Super Admin role.")
