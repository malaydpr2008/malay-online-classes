"""The institute service's tables (formerly Vidya Setu). Rows with an `institute` are read only with
`of(institute)` or a named way in (ADR-0019; `tests/test_source.py`)."""

from .documents import ClassDay, ClassDayLog, DocumentSettings, IssuedDocument, Kind, Mark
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
from .pages import PagePicture, PublicPage
from .students import (
    Batch,
    Course,
    FormChoices,
    JoinCode,
    Registration,
    Series,
    Student,
    StudentAccess,
    StudentLog,
    StudentPaper,
)

__all__ = [
    "RUN_SETU",
    "Batch",
    "ClassDay",
    "ClassDayLog",
    "Course",
    "DocumentSettings",
    "FormChoices",
    "Institute",
    "Invite",
    "IssuedDocument",
    "JoinCode",
    "Kind",
    "Mark",
    "PagePicture",
    "Paper",
    "Person",
    "PublicPage",
    "Record",
    "Registration",
    "Role",
    "Series",
    "SetuSettings",
    "StepCode",
    "Student",
    "StudentAccess",
    "StudentLog",
    "StudentPaper",
    "in_order",
]
