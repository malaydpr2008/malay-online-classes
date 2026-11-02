import pytest
from allauth.account.models import EmailAddress
from django.core.management import call_command

from accounts import roles
from accounts.models import User

pytestmark = pytest.mark.django_db


def test_seed_creates_a_verified_super_admin_idempotently(settings):
    settings.DEV_ADMIN_EMAIL = "Owner@Example.com"
    settings.DEV_ADMIN_PASSWORD = "Strong-pass-2026"
    call_command("seed_demo")
    call_command("seed_demo")
    user = User.objects.get()
    assert user.email == "owner@example.com"
    assert user.is_superuser and user.is_staff
    assert roles.role_names(user) == [roles.SUPER_ADMIN]
    assert EmailAddress.objects.get(user=user).verified
    assert user.check_password("Strong-pass-2026")
