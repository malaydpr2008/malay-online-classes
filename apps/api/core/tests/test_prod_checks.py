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
    # debug, secret, hosts, mfa key, dummy, locmem email (test backend), empty revalidate secret
    assert len(errors) == 7
    assert all(e.level >= 40 for e in errors)  # ERROR
