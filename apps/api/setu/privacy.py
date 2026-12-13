"""The institute service part (formerly Vidya Setu) of a member's data export (FR-017)."""

from __future__ import annotations

from typing import Any

from accounts.models import User

from .models import Institute, Person, Registration, StudentAccess
from .services import APPLICATION_FIELDS


def export_section(user: User) -> dict[str, Any]:
    applications = Institute.objects.filter(applied_by=user)
    return {
        "places": [
            {
                "institute": person.institute.name,
                "roles": person.roles,
                "since": person.created_at.isoformat(),
            }
            for person in Person.objects.held_by(user)
        ],
        "applications": [
            {
                **{field: getattr(institute, field) for field in APPLICATION_FIELDS},
                "status": institute.status,
                "reason": institute.reason,
                "applied_at": institute.applied_at.isoformat(),
            }
            for institute in applications
        ],
        "registrations": [
            {
                "institute": row.institute.name,
                "course": row.course.name,
                "status": row.status,
                "reason": row.reason,
                "sent": row.created_at.isoformat(),
                # empty once it is a student: then it is the institute's record, listed below
                "name": row.name,
                "born": row.born.isoformat() if row.born else "",
                "phone": row.phone,
                "details": row.details,
            }
            for row in Registration.objects.held_by(user)
        ],
        "students": [
            {
                "institute": access.institute.name,
                "number": access.student.number,
                "name": access.student.name,
                "relation": access.relation,
                "course": access.student.course.name,
                "batch": access.student.batch.name if access.student.batch else "",
            }
            for access in StudentAccess.objects.held_by(user)
        ],
    }


def on_account_deletion(sender: Any, instance: User, **kwargs: Any) -> None:
    """What still waits goes with the account. A student stays the institute's record."""
    Registration.objects.held_by(instance).undecided().delete()
