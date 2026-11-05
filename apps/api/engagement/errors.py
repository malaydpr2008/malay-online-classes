"""API errors with a stable `code` the clients can act on (contracts/engagement-api.md)."""

from __future__ import annotations

from rest_framework import status
from rest_framework.exceptions import APIException


class EngagementError(APIException):
    def __init__(self, code: str, detail: str, status_code: int) -> None:
        self.status_code = status_code
        super().__init__({"code": code, "detail": detail})


def invalid_text() -> EngagementError:
    return EngagementError(
        "invalid_text", "Comments are 1 to 2,000 characters.", status.HTTP_400_BAD_REQUEST
    )


def comments_closed() -> EngagementError:
    return EngagementError("comments_closed", "Comments are closed.", status.HTTP_403_FORBIDDEN)


def parent_unavailable() -> EngagementError:
    return EngagementError(
        "parent_unavailable", "This comment is no longer available.", status.HTTP_409_CONFLICT
    )


def edit_window_over() -> EngagementError:
    return EngagementError(
        "edit_window_over", "Comments can be edited for 15 minutes.", status.HTTP_403_FORBIDDEN
    )


def forbidden() -> EngagementError:
    return EngagementError("forbidden", "You can't do this.", status.HTTP_403_FORBIDDEN)


def staff_2fa_required() -> EngagementError:
    return EngagementError(
        "staff_2fa_required", "Confirm your two-step code first.", status.HTTP_403_FORBIDDEN
    )


def not_available() -> EngagementError:
    return EngagementError(
        "not_available", "This can't be done to this comment.", status.HTTP_409_CONFLICT
    )


def already_handled() -> EngagementError:
    return EngagementError(
        "already_handled", "This comment has already been handled.", status.HTTP_409_CONFLICT
    )
