"""Vidya Setu's tables. Rows with an `institute` are read only with `of(institute)` or a named way
in (ADR-0019; `tests/test_source.py`)."""

from .institutes import (
    RUN_SETU,
    Institute,
    Invite,
    Paper,
    Person,
    Record,
    Role,
    SetuSettings,
    StepCode,
    in_order,
)
from .students import (
    Batch,
    Course,
    FormChoices,
    Registration,
    Series,
    Student,
    StudentAccess,
    StudentLog,
)

__all__ = [
    "RUN_SETU",
    "Batch",
    "Course",
    "FormChoices",
    "Institute",
    "Invite",
    "Paper",
    "Person",
    "Record",
    "Registration",
    "Role",
    "Series",
    "SetuSettings",
    "StepCode",
    "Student",
    "StudentAccess",
    "StudentLog",
    "in_order",
]
