"""FR-008 (+ slice 001 R15): production refuses unsafe settings."""

from typing import Any

import pytest
from django.test import override_settings

from config.settings.guards import production_settings_errors
from core.checks import check_production_settings

GOOD: dict[str, Any] = {
    "debug": False,
    "secret_key": "k" * 64,
    "allowed_hosts": ["malayonlineclasses.example"],
    "mfa_encryption_key": "dGVzdC1vbmx5LWtleS1ub3Qtc2VjcmV0LTAxMjM0NTY=",
    "dummy_social": False,
    "email_backend": "django.core.mail.backends.smtp.EmailBackend",
    "cms_revalidate_secret": "r" * 40,
}


def test_valid_production_settings_have_no_errors():
    assert production_settings_errors(**GOOD) == []


@pytest.mark.parametrize(
    ("change", "fragment"),
    [
        ({"debug": True}, "DEBUG"),
        ({"secret_key": ""}, "SECRET_KEY"),
        ({"secret_key": "short-key"}, "SECRET_KEY"),
        ({"secret_key": "django-insecure-" + "x" * 60}, "SECRET_KEY"),
        ({"allowed_hosts": []}, "ALLOWED_HOSTS"),
        ({"mfa_encryption_key": ""}, "MFA_ENCRYPTION_KEY"),
        ({"mfa_encryption_key": "not-a-fernet-key"}, "MFA_ENCRYPTION_KEY"),
        ({"dummy_social": True}, "ENABLE_DUMMY_SOCIAL"),
        ({"email_backend": "django.core.mail.backends.console.EmailBackend"}, "EMAIL_URL"),
        ({"email_backend": "django.core.mail.backends.locmem.EmailBackend"}, "EMAIL_URL"),
        ({"cms_revalidate_secret": ""}, "CMS_REVALIDATE_SECRET"),
        ({"cms_revalidate_secret": "too-short"}, "CMS_REVALIDATE_SECRET"),
    ],
)
def test_each_unsafe_setting_is_reported(change, fragment):
    errors = production_settings_errors(**{**GOOD, **change})
    assert len(errors) == 1
    assert fragment in errors[0]


def test_ci_allows_test_features_but_not_weak_secrets():
    relaxed = {**GOOD, "dummy_social": True, "allow_test_features": True}
    assert production_settings_errors(**relaxed) == []
    assert production_settings_errors(**{**relaxed, "secret_key": "short"})
    assert production_settings_errors(**{**relaxed, "debug": True})


def test_system_check_inactive_outside_production():
    with override_settings(MOC_ENFORCE_PROD_CHECKS=False, DEBUG=True):
        assert check_production_settings(None) == []


def test_system_check_reports_errors_in_production():
    with override_settings(
        MOC_ENFORCE_PROD_CHECKS=True,
        DEBUG=True,
        SECRET_KEY="short",
        ALLOWED_HOSTS=[],
        MFA_ENCRYPTION_KEY="",
        ENABLE_DUMMY_SOCIAL=True,
        CMS_REVALIDATE_SECRET="",
    ):
        errors = check_production_settings(None)
    assert {e.id for e in errors} == {"moc.E001"}
    # debug, secret, hosts, mfa key, dummy, locmem email (test backend), empty revalidate secret,
    # plus the slice 014 checks the test settings also fail (insecure cookies, no Redis password…)
    text = " ".join(e.msg for e in errors)
    for fragment in (
        "DEBUG",
        "SECRET_KEY",
        "ALLOWED_HOSTS",
        "MFA_ENCRYPTION_KEY",
        "ENABLE_DUMMY_SOCIAL",
        "EMAIL_URL",
        "CMS_REVALIDATE_SECRET",
        "SESSION_COOKIE_SECURE",
    ):
        assert fragment in text
    assert all(e.level >= 40 for e in errors)  # ERROR


# --- slice 014: the values production adds (FR-011, FR-019) ---

GOOD_014: dict[str, Any] = {
    **GOOD,
    "email_host": "smtp-relay.brevo.com",
    "default_from_email": "Malay Online Classes <no-reply@malayonlineclasses.example>",
    "site_url": "https://malayonlineclasses.example",
    "csrf_trusted_origins": ["https://malayonlineclasses.example"],
    "tusd_hook_secret": "t" * 40,
    "cache_url": "redis://:p4ssword@redis:6379/3",
    "celery_broker_url": "redis://:p4ssword@redis:6379/4",
    "session_cookie_secure": True,
    "csrf_cookie_secure": True,
}


def test_valid_slice_014_settings_have_no_errors():
    assert production_settings_errors(**GOOD_014) == []


def test_sender_on_a_subdomain_of_the_sender_domain_is_fine():
    site = {**GOOD_014, "site_url": "https://www.malayonlineclasses.example"}
    assert production_settings_errors(**site) == []


@pytest.mark.parametrize(
    ("change", "fragment"),
    [
        ({"email_host": "mailpit"}, "EMAIL_URL"),
        ({"email_host": "localhost"}, "EMAIL_URL"),
        ({"email_host": "127.0.0.1"}, "EMAIL_URL"),
        ({"email_host": "mail.home.local"}, "EMAIL_URL"),
        ({"default_from_email": "no-reply@malayonlineclasses.local"}, "DEFAULT_FROM_EMAIL"),
        ({"default_from_email": "Me <someone@gmail.com>"}, "DEFAULT_FROM_EMAIL"),
        ({"allowed_hosts": ["*"]}, "ALLOWED_HOSTS"),
        ({"csrf_trusted_origins": []}, "CSRF_TRUSTED_ORIGINS"),
        ({"tusd_hook_secret": "short"}, "TUSD_HOOK_SECRET"),
        ({"cache_url": "redis://redis:6379/3"}, "CACHE_URL"),
        ({"celery_broker_url": "redis://redis:6379/4"}, "CELERY_BROKER_URL"),
        ({"session_cookie_secure": False}, "SESSION_COOKIE_SECURE"),
        ({"csrf_cookie_secure": False}, "CSRF_COOKIE_SECURE"),
    ],
)
def test_each_unsafe_slice_014_setting_is_reported(change, fragment):
    errors = production_settings_errors(**{**GOOD_014, **change})
    assert len(errors) == 1, errors
    assert fragment in errors[0]


def test_ci_allows_mail_catcher_plain_http_and_no_redis_password():
    ci = {
        **GOOD_014,
        "allow_test_features": True,
        "email_host": "mailpit",
        "default_from_email": "no-reply@malayonlineclasses.local",
        "site_url": "http://127.0.0.1:8080",
        "csrf_trusted_origins": [],
        "cache_url": "redis://redis:6379/3",
        "celery_broker_url": "redis://redis:6379/4",
        "session_cookie_secure": False,
        "csrf_cookie_secure": False,
    }
    assert production_settings_errors(**ci) == []
    # never: a wildcard host or a short hook secret
    assert production_settings_errors(**{**ci, "allowed_hosts": ["*"]})
    assert production_settings_errors(**{**ci, "tusd_hook_secret": "x"})
