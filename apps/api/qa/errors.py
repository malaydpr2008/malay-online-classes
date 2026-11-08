"""API errors with a stable `code` the clients can act on (contracts/qa-api.md)."""

from __future__ import annotations

from rest_framework import status
from rest_framework.exceptions import APIException


class QaError(APIException):
    def __init__(self, code: str, detail: str, status_code: int) -> None:
        self.status_code = status_code
        super().__init__({"code": code, "detail": detail})


def invalid_title() -> QaError:
    return QaError(
        "invalid_title", "Questions are 10 to 150 characters.", status.HTTP_400_BAD_REQUEST
    )


def invalid_details() -> QaError:
    return QaError(
        "invalid_details", "Details are up to 1,500 characters.", status.HTTP_400_BAD_REQUEST
    )


def not_allowed() -> QaError:
    """A transition the state table doesn't have, or another decision got there first."""
    return QaError(
        "not_allowed", "This question can't be changed this way now.", status.HTTP_409_CONFLICT
    )
