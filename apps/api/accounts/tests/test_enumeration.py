"""SC-004: responses must not reveal whether an email is registered."""

import pytest
from django.contrib.auth import get_user_model
from django.core import mail

from .conftest import last_code, post, signup

User = get_user_model()
pytestmark = pytest.mark.django_db


@pytest.fixture
def existing(api):
    signup(api, email="taken@x.com")
    post(api, "/auth/email/verify", {"key": last_code()})
    mail.outbox.clear()
    return "taken@x.com"


def shape(response):
    body = response.json()
    flows = sorted(f["id"] for f in body.get("data", {}).get("flows", []) if f.get("is_pending"))
    return response.status_code, flows, sorted(e.get("code") for e in body.get("errors", []))


def test_signup_with_existing_email_looks_like_a_new_signup(existing):
    from django.core.cache import cache
    from rest_framework.test import APIClient

    cache.clear()  # outside the 1-code-per-minute window of the fixture's own sign-up
    known = signup(APIClient(), email=existing)
    unknown = signup(APIClient(), email="fresh@x.com")
    assert shape(known) == shape(unknown)
    assert User.objects.filter(email=existing).count() == 1
    # the real owner is told someone tried
    assert any(m.to == [existing] and "sign up" in m.subject.lower() for m in mail.outbox)


def test_failed_login_is_identical_for_known_and_unknown_emails(existing):
    from rest_framework.test import APIClient

    known = post(APIClient(), "/auth/login", {"email": existing, "password": "Wrong-pass-0000"})
    unknown = post(
        APIClient(), "/auth/login", {"email": "nobody@x.com", "password": "Wrong-pass-0000"}
    )
    assert shape(known) == shape(unknown)


def test_reset_request_is_identical_and_only_known_get_mail(existing):
    from rest_framework.test import APIClient

    known = post(APIClient(), "/auth/password/request", {"email": existing})
    unknown = post(APIClient(), "/auth/password/request", {"email": "nobody@x.com"})
    assert shape(known) == shape(unknown)
    assert [m.to for m in mail.outbox] == [[existing]]
