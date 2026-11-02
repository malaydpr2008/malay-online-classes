"""FR-002/FR-003, contracts/permissions.md: roles → Wagtail rights; Editors can't publish."""

import pytest
from django.contrib.auth.models import Group

from accounts import roles
from accounts.tests.test_admin_2fa import make_user

from .factories import build_site

pytestmark = pytest.mark.django_db


def perms_for(role: str):
    user, _ = make_user(f"{role.replace(' ', '').lower()}@x.com", role=role)
    return user


def test_wagtail_demo_groups_are_gone():
    assert not Group.objects.filter(name__in=["Editors", "Moderators"]).exists()


@pytest.mark.parametrize(
    ("role", "access"),
    [(roles.ADMIN, True), (roles.CONTENT_EDITOR, True), (roles.REVIEWER, True),
     (roles.SUPER_ADMIN, True), (roles.INSTRUCTOR, False), (roles.FRONT_DESK, False),
     (roles.ACCOUNTANT, False), (roles.TEACHER, False)],
)  # fmt: skip
def test_admin_access_by_role(role, access):
    assert perms_for(role).has_perm("wagtailadmin.access_admin") is access


def test_page_rights_per_role():
    home = build_site()["home"]
    editor = home.permissions_for_user(perms_for(roles.CONTENT_EDITOR))
    reviewer = home.permissions_for_user(perms_for(roles.REVIEWER))
    admin = home.permissions_for_user(perms_for(roles.ADMIN))
    assert editor.can_edit() and editor.can_add_subpage() and not editor.can_publish()
    assert reviewer.can_edit() and reviewer.can_publish() and not reviewer.can_add_subpage()
    assert (
        admin.can_edit() and admin.can_publish() and admin.can_add_subpage() and admin.can_delete()
    )


def test_site_chrome_and_settings_are_admin_only():
    editor, reviewer, admin = (
        perms_for(roles.CONTENT_EDITOR),
        perms_for(roles.REVIEWER),
        perms_for(roles.ADMIN),
    )
    for perm in (
        "cms.change_navigationmenu",
        "cms.change_footer",
        "cms.change_announcement",
        "cms.change_sitesettings",
    ):
        assert admin.has_perm(perm)
        assert not editor.has_perm(perm)
        assert not reviewer.has_perm(perm)
    assert editor.has_perm("cms.add_testimonial")
    assert editor.has_perm("wagtail_localize.submit_translation")


def test_cms_roles_stay_staff_and_learners_have_nothing():
    learner, _ = make_user("learner@x.com", staff=False)
    assert not learner.has_perm("wagtailadmin.access_admin")
    assert perms_for(roles.CONTENT_EDITOR).is_staff
