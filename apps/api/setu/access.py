"""Who sees the institute service (formerly Vidya Setu), and who may open an institute (spec FR-001,
FR-002)."""

from __future__ import annotations

from accounts.models import User

from .models import Institute, Person, Registration, SetuSettings, StudentAccess

Status = Institute.Status


def may_apply(user: User) -> bool:
    """Our own staff until the owner opens it to every member."""
    return user.is_active and (user.is_staff or bool(SetuSettings.load().open_to_members))


def needs_telegram(user: User) -> bool:
    """Telegram is mandatory for institutes (V12), so these people may always connect it."""
    return may_apply(user) or Person.objects.held_by(user).exists()


def applications_of(user: User) -> list[Institute]:
    """The person's own applications that aren't approved (yet)."""
    return list(
        Institute.objects.filter(applied_by=user, status__in=[Status.WAITING, Status.DECLINED])
    )


def shown_to(user: User) -> bool:
    """Also who registered somewhere, and who sees a student: their page is in the institute
    service."""
    return (
        needs_telegram(user)
        or bool(applications_of(user))
        or StudentAccess.objects.held_by(user).exists()
        or Registration.objects.held_by(user).exists()
    )
