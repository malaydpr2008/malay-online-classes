"""The Vidya Setu part of a member's data export (FR-017)."""

from __future__ import annotations

from typing import Any

from accounts.models import User

from .models import Institute, Person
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
    }
