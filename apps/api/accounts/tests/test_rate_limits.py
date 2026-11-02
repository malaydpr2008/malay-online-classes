"""FR-007: repeated failures are rate-limited (allauth rate limits, cache-backed).

allauth answers a locked-out login with 400 + error code `too_many_login_attempts` and other
limits with HTTP 429; the web maps both to "too many attempts" (contracts/auth-flows.md).
"""

import pytest
from rest_framework.test import APIClient

from .conftest import last_code, post, signup

pytestmark = pytest.mark.django_db


def locked(response) -> bool:
    if response.status_code == 429:
        return True
    return any(
        e.get("code") == "too_many_login_attempts" for e in response.json().get("errors", [])
    )


def test_failed_logins_for_one_email_are_limited():
    client = APIClient()
    signup(client, email="victim@x.com")
    post(client, "/auth/email/verify", {"key": last_code()})
    results = [
        locked(
            post(
                APIClient(), "/auth/login", {"email": "victim@x.com", "password": f"Wrong-{i}-pass"}
            )
        )
        for i in range(12)
    ]
    assert results[:10] == [False] * 10  # the first 10 attempts are allowed
    assert all(results[10:])


def test_reset_requests_are_limited_per_email():
    results = [
        locked(post(APIClient(), "/auth/password/request", {"email": "someone@x.com"}))
        for _ in range(5)
    ]
    assert results[:3] == [False] * 3
    assert any(results[3:])
