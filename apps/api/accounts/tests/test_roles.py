"""Role invariants — specs/001-accounts-auth/contracts/roles.md."""

import importlib

import pytest
from django.apps import apps as global_apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import transaction

from accounts import roles
from accounts.models import AuthEvent
from accounts.roles import RoleError

User = get_user_model()
pytestmark = pytest.mark.django_db


def group(name):
    return Group.objects.get(name=name)


@pytest.fixture
def user():
    return User.objects.create_user(email="r@x.com", password="pw-123456789")


def test_ten_roles_are_seeded():
    assert set(Group.objects.values_list("name", flat=True)) >= set(roles.ALL_ROLES)
    assert len(roles.ALL_ROLES) == 10


def test_seeding_is_idempotent():
    seed = importlib.import_module("accounts.migrations.0003_seed_roles")
    seed.seed_roles(global_apps, None)
    seed.seed_roles(global_apps, None)
    assert Group.objects.filter(name__in=roles.ALL_ROLES).count() == 10


@pytest.mark.parametrize("role", [r for r in roles.ALL_ROLES if r != roles.STUDENT])
def test_staff_roles_make_user_staff(user, role):
    user.groups.add(group(role))
    user.refresh_from_db()
    assert user.is_staff is True


def test_student_role_is_not_staff(user):
    user.groups.add(group(roles.STUDENT))
    user.refresh_from_db()
    assert user.is_staff is False


def test_removing_last_staff_role_clears_is_staff(user):
    user.groups.add(group(roles.CONTENT_EDITOR), group(roles.STUDENT))
    user.groups.remove(group(roles.CONTENT_EDITOR))
    user.refresh_from_db()
    assert user.is_staff is False


def test_clear_resets_flags(user):
    user.groups.add(group(roles.ADMIN))
    user.groups.clear()
    user.refresh_from_db()
    assert (user.is_staff, user.is_superuser) == (False, False)


def test_super_admin_group_means_superuser(user):
    keeper = User.objects.create_user(email="keeper@x.com", password="pw-123456789")
    keeper.groups.add(group(roles.SUPER_ADMIN))
    user.groups.add(group(roles.SUPER_ADMIN))
    user.refresh_from_db()
    assert user.is_superuser and user.is_staff
    user.groups.remove(group(roles.SUPER_ADMIN))
    user.refresh_from_db()
    assert not user.is_superuser and not user.is_staff


def test_reverse_side_add_also_syncs(user):
    group(roles.TEACHER).user_set.add(user)
    user.refresh_from_db()
    assert user.is_staff


def test_last_super_admin_cannot_lose_role(user):
    user.groups.add(group(roles.SUPER_ADMIN))
    with pytest.raises(RoleError), transaction.atomic():
        user.groups.remove(group(roles.SUPER_ADMIN))
    with pytest.raises(RoleError), transaction.atomic():
        user.groups.clear()
    assert user.groups.filter(name=roles.SUPER_ADMIN).exists()


def test_can_assign_rules(user):
    admin = User.objects.create_user(email="admin@x.com", password="pw-123456789")
    admin.groups.add(group(roles.ADMIN))
    superuser = User.objects.create_user(email="su@x.com", password="pw-123456789")
    superuser.groups.add(group(roles.SUPER_ADMIN))
    superuser.refresh_from_db()
    admin.refresh_from_db()

    assert roles.can_assign(superuser, group(roles.SUPER_ADMIN))
    assert not roles.can_assign(admin, group(roles.SUPER_ADMIN))
    assert roles.can_assign(admin, group(roles.CONTENT_EDITOR))
    assert not roles.can_assign(user, group(roles.CONTENT_EDITOR))


def test_role_changes_are_audited(user):
    user.groups.add(group(roles.ACCOUNTANT))
    user.groups.remove(group(roles.ACCOUNTANT))
    events = list(AuthEvent.objects.filter(target=user).order_by("created_at", "id"))
    assert [(e.event, e.detail["role"]) for e in events] == [
        ("role_granted", "Accountant"),
        ("role_revoked", "Accountant"),
    ]


def test_grant_role_command(user):
    from django.core.management import call_command

    call_command("grant_role", user.email.upper(), roles.TEACHER)
    user.refresh_from_db()
    assert user.is_staff and roles.TEACHER in roles.role_names(user)
    call_command("grant_role", user.email, roles.TEACHER, "--revoke")
    user.refresh_from_db()
    assert not user.is_staff


def test_admins_can_read_the_audit_trails():
    admin_group = Group.objects.get(name=roles.ADMIN)
    codenames = set(admin_group.permissions.values_list("content_type__app_label", "codename"))
    assert {
        ("accounts", "view_authevent"),
        ("accounts", "view_consentrecord"),
        ("auditlog", "view_logentry"),
    } <= codenames
