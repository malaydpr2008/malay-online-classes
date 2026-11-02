from collections.abc import Callable

from django.conf import settings
from django.http import HttpRequest, HttpResponse

from .context import current_request


class StaffSessionPolicyMiddleware:
    """Staff sessions end after 12 h of inactivity; learners keep 30 days (refreshed on use).

    Also exposes the current request to signal handlers (audit trail actor, IP, user agent).
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        token = current_request.set(request)
        try:
            user = getattr(request, "user", None)
            if user is not None and user.is_authenticated and hasattr(request, "session"):
                if user.is_staff:
                    request.session.set_expiry(settings.STAFF_SESSION_IDLE_SECONDS)
                else:
                    request.session.set_expiry(settings.SESSION_COOKIE_AGE)
            return self.get_response(request)
        finally:
            current_request.reset(token)
