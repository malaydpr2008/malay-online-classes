import re

import pytest
from django.core import mail
from django.core.cache import cache
from rest_framework.test import APIClient

BROWSER = "/_allauth/browser/v1"


@pytest.fixture(autouse=True)
def _clean_rate_limits():
    cache.clear()  # allauth rate limits live in the cache
    yield
    cache.clear()


@pytest.fixture
def api():
    return APIClient()


def post(client, path, data, **headers):
    return client.post(f"{BROWSER}{path}", data, format="json", **headers)


def last_code() -> str:
    """The 6-digit code from the most recent email (verification or reset)."""
    assert mail.outbox, "no email was sent"
    match = re.search(r"\b(\d{6})\b", str(mail.outbox[-1].body))
    assert match, mail.outbox[-1].body
    return match.group(1)


def signup(
    client, email="new@x.com", password="Strong-pass-2026", full_name="Asha Verma", **headers
):
    payload = {"email": email, "password": password, "full_name": full_name, "accept_terms": True}
    return post(client, "/auth/signup", payload, **headers)
