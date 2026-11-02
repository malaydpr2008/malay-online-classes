from django.http import HttpRequest
from rest_framework.authentication import SessionAuthentication


class BrowserSessionAuthentication(SessionAuthentication):
    """Django session + CSRF (web client).

    Advertises an auth scheme so anonymous calls get 401 instead of 403.
    """

    def authenticate_header(self, request: HttpRequest) -> str:
        return 'Session realm="api"'
