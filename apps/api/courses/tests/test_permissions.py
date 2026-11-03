"""Roles → course rights (FR-013, contracts/permissions.md); US1 acceptance at the API level."""

import pytest
from django.test import Client

from accounts import roles
from accounts.tests.test_admin_2fa import make_user
from cms.tests.factories import staff_client
from courses.models import ChapterPage, LessonPage

from .factories import course, site, translate_course

pytestmark = pytest.mark.django_db


def user(role):
    return make_user(f"{role.replace(' ', '').lower()}@x.com", role=role)[0]


def test_course_page_rights_per_role():
    site()
    page = course()
    editor = page.permissions_for_user(user(roles.CONTENT_EDITOR))
    reviewer = page.permissions_for_user(user(roles.REVIEWER))
    admin = page.permissions_for_user(user(roles.ADMIN))
    instructor = page.permissions_for_user(user(roles.INSTRUCTOR))
    assert editor.can_add_subpage() and editor.can_edit() and not editor.can_publish()
    assert reviewer.can_edit() and reviewer.can_publish()
    assert admin.can_publish() and admin.can_delete()
    assert not instructor.can_edit() and not instructor.can_add_subpage()


@pytest.mark.parametrize(
    ("role", "perm", "allowed"),
    [
        (roles.CONTENT_EDITOR, "courses.add_subject", True),
        (roles.CONTENT_EDITOR, "courses.delete_subject", False),
        (roles.CONTENT_EDITOR, "courses.publish_learningpath", False),
        (roles.REVIEWER, "courses.publish_learningpath", True),
        (roles.REVIEWER, "courses.add_tag", False),
        (roles.ADMIN, "courses.delete_instructor", True),
        (roles.ADMIN, "wagtailredirects.change_redirect", True),
        (roles.CONTENT_EDITOR, "wagtailredirects.change_redirect", False),
        (roles.INSTRUCTOR, "courses.change_subject", False),
    ],
)
def test_snippet_rights(role, perm, allowed):
    assert user(role).has_perm(perm) is allowed


def test_instructor_has_no_cms_access():
    client = staff_client("instructor@x.com", roles.INSTRUCTOR)
    assert client.get("/cms-admin/").status_code in (302, 403)


def is_public(slug="algebra-basics", locale="en"):
    return Client().get(f"/api/v1/courses/{slug}/", {"locale": locale}).status_code == 200


def test_acceptance_us1_editor_submits_reviewer_publishes_in_two_languages():
    """A 3-chapter text course: drafted by an Editor, public only after a Reviewer approves."""
    site()
    editor, reviewer = user(roles.CONTENT_EDITOR), user(roles.REVIEWER)
    page = course(chapters=3, lessons=2, publish=False)
    revision = page.save_revision(user=editor)
    state = page.get_workflow().start(page, editor)
    assert not is_public()
    state.current_task_state.approve(user=reviewer)
    assert is_public()
    page.refresh_from_db()
    assert page.live and page.get_latest_revision().pk >= revision.pk
    data = Client().get("/api/v1/courses/algebra-basics/").json()
    assert len(data["chapters"]) == 3 and data["lesson_count"] == 7
    translate_course(page)
    hi = Client().get("/api/v1/courses/algebra-basics/", {"locale": "hi"}).json()
    assert hi["fallback"] is False and len(hi["chapters"]) == 3
    assert ChapterPage.objects.filter(locale__language_code="hi").count() == 3
    assert LessonPage.objects.filter(locale__language_code="hi").count() == 7
