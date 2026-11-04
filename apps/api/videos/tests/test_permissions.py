"""Roles → video library rights (contracts/permissions.md)."""

import pytest

from accounts import roles
from accounts.tests.test_admin_2fa import make_user

pytestmark = pytest.mark.django_db


def user(role):
    return make_user(f"{role.replace(' ', '').lower()}@x.com", role=role)[0]


@pytest.mark.parametrize(
    ("role", "allowed"),
    [
        (roles.SUPER_ADMIN, {"view", "add", "change", "delete"}),
        (roles.ADMIN, {"view", "add", "change", "delete"}),
        (roles.CONTENT_EDITOR, {"view", "add", "change"}),
        (roles.REVIEWER, {"view"}),
        (roles.INSTRUCTOR, set()),
    ],
)
def test_video_library_rights(role, allowed):
    member = user(role)
    for action in ("view", "add", "change", "delete"):
        assert member.has_perm(f"videos.{action}_videoasset") is (action in allowed), action


def test_learner_has_no_video_rights():
    learner = make_user("learner@x.com", staff=False)[0]
    assert not learner.has_perm("videos.view_videoasset")
