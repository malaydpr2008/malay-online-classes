"""Slice 026g Q4: sign in by an emailed code everywhere; the password is optional (T022, FR-006)."""

from __future__ import annotations

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.core import mail

from .conftest import last_code, post, signup

User = get_user_model()
pytestmark = pytest.mark.django_db


def _member(email: str = "asha@x.com"):
    user = User.objects.create_user(email=email, password="Strong-pass-2026")
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=True)
    return user


def test_a_member_signs_in_with_the_emailed_code(api):
    user = _member()
    asked = post(api, "/auth/code/request", {"email": "asha@x.com"})
    assert asked.status_code == 401  # a pending login_by_code flow
    code = last_code()
    assert len(code) == 6 and code.isdigit()
    done = post(api, "/auth/code/confirm", {"code": code})
    assert done.status_code == 200, done.content
    assert done.json()["data"]["user"]["id"] == user.pk


def test_an_unknown_email_gets_the_same_answer_and_no_email(api):
    _member()
    known = post(api, "/auth/code/request", {"email": "asha@x.com"})
    mail.outbox.clear()
    unknown = post(api, "/auth/code/request", {"email": "nobody@x.com"})
    assert unknown.status_code == known.status_code
    assert mail.outbox == []


def test_five_wrong_codes_end_the_attempt(api):
    _member()
    post(api, "/auth/code/request", {"email": "asha@x.com"})
    code = last_code()
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        post(api, "/auth/code/confirm", {"code": wrong})
    late = post(api, "/auth/code/confirm", {"code": code})
    assert late.status_code != 200


def test_the_code_lasts_fifteen_minutes(settings):
    assert settings.ACCOUNT_LOGIN_BY_CODE_TIMEOUT == 15 * 60
    assert settings.ACCOUNT_LOGIN_BY_CODE_MAX_ATTEMPTS == 5


def test_the_code_email_is_bilingual():
    from django.template.loader import render_to_string
    from django.utils import translation

    with translation.override("hi"):
        hindi = render_to_string("account/email/login_code_subject.txt", {"code": "123456"})
    assert "साइन-इन कोड: 123456" in hindi
    english = render_to_string("account/email/login_code_subject.txt", {"code": "123456"})
    assert "Your sign-in code: 123456" in english


def test_sign_up_without_a_password_then_the_verification_code(api):
    created = post(
        api,
        "/auth/signup",
        {"email": "new@x.com", "full_name": "Ravi", "accept_terms": True},
    )
    assert created.status_code == 401, created.content  # verify_email pending
    done = post(api, "/auth/email/verify", {"key": last_code()})
    assert done.status_code == 200, done.content
    user = User.objects.get(email="new@x.com")
    assert not user.has_usable_password()


def test_sign_up_with_a_password_is_unchanged(api):
    assert signup(api).status_code == 401
    post(api, "/auth/email/verify", {"key": last_code()})
    assert User.objects.get(email="new@x.com").has_usable_password()


def test_password_sign_in_still_works(api):
    _member()
    done = post(api, "/auth/login", {"email": "asha@x.com", "password": "Strong-pass-2026"})
    assert done.status_code == 200
