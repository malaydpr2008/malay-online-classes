"""T042: the user admin enforces role-assignment rules and can reset a user's 2FA."""

from typing import Any

import pytest
from allauth.mfa.models import Authenticator
from allauth.mfa.totp.internal.auth import TOTP, generate_totp_secret
from django.contrib import admin
from django.contrib.auth.models import Group
from django.contrib.messages.storage.fallback import FallbackStorage
from django.core import mail
from django.test import RequestFactory

from accounts import roles
from accounts.models import AuthEvent, User

pytestmark = pytest.mark.django_db
PASSWORD = "Strong-pass-2026"


def make(email: str, *role_names: str) -> User:
    user = User.objects.create_user(email=email, password=PASSWORD)
    for name in role_names:
        user.groups.add(Group.objects.get(name=name))
    return user


def admin_request(actor: User) -> Any:
    request: Any = RequestFactory().post("/admin/accounts/user/")
    request.user = actor
    request.session = {}
    request._messages = FallbackStorage(request)
    return request


def change_form(actor: User, target: User, group_names: list[str]):
    model_admin = admin.site._registry[User]
    request = admin_request(actor)
    form_class = model_admin.get_form(request, target)
    data = {
        "email": target.email,
        "full_name": target.full_name,
        "preferred_language": target.preferred_language,
        "is_active": "on",
        "groups": [Group.objects.get(name=n).pk for n in group_names],
        "date_joined_0": "2026-01-01",
        "date_joined_1": "00:00:00",
    }
    return form_class(data, instance=target)


def test_admin_can_grant_staff_roles():
    actor = make("a@x.com", roles.ADMIN)
    target = make("t@x.com")
    form = change_form(actor, target, [roles.TEACHER])
    assert form.is_valid(), form.errors


def test_admin_cannot_grant_super_admin():
    actor = make("a@x.com", roles.ADMIN)
    target = make("t@x.com")
    form = change_form(actor, target, [roles.SUPER_ADMIN])
    assert not form.is_valid()
    assert roles.SUPER_ADMIN in str(form.errors["groups"])


def test_non_admin_staff_cannot_change_roles():
    actor = make("e@x.com", roles.CONTENT_EDITOR)
    target = make("t@x.com")
    assert not change_form(actor, target, [roles.TEACHER]).is_valid()


def test_last_super_admin_is_protected_in_the_form():
    actor = make("su@x.com", roles.SUPER_ADMIN)
    form = change_form(actor, actor, [roles.ADMIN])
    assert not form.is_valid()
    assert "last active Super Admin" in str(form.errors["groups"])


def test_staff_flags_are_read_only():
    model_admin = admin.site._registry[User]
    actor = make("su@x.com", roles.SUPER_ADMIN)
    readonly = model_admin.get_readonly_fields(admin_request(actor), actor)
    assert {"is_staff", "is_superuser"} <= set(readonly)


def test_reset_2fa_action_removes_authenticators_audits_and_emails(
    django_capture_on_commit_callbacks,
):
    actor = make("su@x.com", roles.SUPER_ADMIN)
    target = make("t@x.com", roles.TEACHER)
    TOTP.activate(target, generate_totp_secret())
    bystander = make("b@x.com", roles.TEACHER)  # no 2FA: skipped, no email

    model_admin: Any = admin.site._registry[User]
    with django_capture_on_commit_callbacks(execute=True):
        model_admin.reset_2fa(
            admin_request(actor), User.objects.filter(pk__in=[target.pk, bystander.pk])
        )

    assert not Authenticator.objects.filter(user=target).exists()
    event = AuthEvent.objects.get(event=AuthEvent.Event.MFA_RESET_BY_ADMIN)
    assert event.actor == actor and event.target == target
    assert [m.to for m in mail.outbox] == [[target.email]]
