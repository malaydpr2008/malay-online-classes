"""FR-008: production must refuse to start in debug mode or with weak/default secrets."""

import pytest
from django.test import override_settings

from config.settings.guards import production_settings_errors
from core.checks import check_production_settings

GOOD_KEY = "k" * 64
GOOD_HOSTS = ["malayonlineclasses.example"]


def test_valid_production_settings_have_no_errors():
    assert (
        production_settings_errors(debug=False, secret_key=GOOD_KEY, allowed_hosts=GOOD_HOSTS) == []
    )


@pytest.mark.parametrize(
    ("kwargs", "fragment"),
    [
        ({"debug": True}, "DEBUG"),
        ({"secret_key": ""}, "SECRET_KEY"),
        ({"secret_key": "short-key"}, "SECRET_KEY"),
        ({"secret_key": "django-insecure-" + "x" * 60}, "SECRET_KEY"),
        ({"allowed_hosts": []}, "ALLOWED_HOSTS"),
    ],
)
def test_each_unsafe_setting_is_reported(kwargs, fragment):
    values = {"debug": False, "secret_key": GOOD_KEY, "allowed_hosts": GOOD_HOSTS, **kwargs}
    errors = production_settings_errors(**values)
    assert len(errors) == 1
    assert fragment in errors[0]


def test_system_check_inactive_outside_production():
    with override_settings(MOC_ENFORCE_PROD_CHECKS=False, DEBUG=True):
        assert check_production_settings(None) == []


def test_system_check_reports_errors_in_production():
    with override_settings(
        MOC_ENFORCE_PROD_CHECKS=True, DEBUG=True, SECRET_KEY="short", ALLOWED_HOSTS=[]
    ):
        errors = check_production_settings(None)
    ids = {e.id for e in errors}
    assert ids == {"moc.E001"}
    assert len(errors) == 3
    assert all(e.level >= 40 for e in errors)  # ERROR
