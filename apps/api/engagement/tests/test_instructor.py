"""Instructors act on their own courses, under the staff 2FA policy (FR-023, FR-024)."""

from unittest.mock import patch

import pytest
from auditlog.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.contenttypes.models import ContentType
from rest_framework.test import APIClient

from accounts import roles
from accounts.policy import AdminDecision
from cms.tests.factories import staff_client
from courses.models import CourseInstructor, CoursePage, LessonPage
from courses.tests.factories import course, instructor, site
from engagement.models import Comment

pytestmark = pytest.mark.django_db


@pytest.fixture
def page():
    site()
    return course(chapters=1, lessons=1, resource_lesson=False)


@pytest.fixture
def teacher(page):
    user = get_user_model().objects.create_user(
        email="teacher@example.com", password="x-Pass-12345", full_name="Asha Verma Private"
    )
    user.groups.add(Group.objects.get(name=roles.INSTRUCTOR))
    person = CourseInstructor.objects.get(page=page).instructor
    person.user = user
    person.save()
    return user


@pytest.fixture
def api_teacher(teacher):
    client = APIClient()
    client.force_authenticate(teacher)
    return client


@pytest.fixture
def with_2fa():
    with patch(
        "engagement.permissions.staff_admin_allowed", return_value=AdminDecision(True)
    ) as mocked:
        yield mocked


@pytest.fixture
def ref(page):
    return {"content_type": ContentType.objects.get_for_model(CoursePage), "object_id": page.pk}


def url(page):
    return f"/api/v1/engagement/course/{page.translation_key}/comments/"


def add(author, ref, text="Hello", **extra):
    return Comment.objects.create(author=author, text=text, **ref, **extra)


def test_badge_and_instructor_name_are_derived_from_the_course(anon, page, ref, teacher, learner):
    add(teacher, ref, "From the teacher")
    add(learner, ref, "From a learner")
    results = {item["text"]: item["author"] for item in anon.get(url(page)).json()["results"]}
    name = CourseInstructor.objects.get(page=page).instructor.name
    assert results["From the teacher"] == {"name": name, "is_instructor": True}
    assert results["From a learner"]["is_instructor"] is False


def test_badge_follows_the_courses_instructors(anon, page, ref, teacher):
    add(teacher, ref)
    CourseInstructor.objects.filter(page=page).delete()
    author = anon.get(url(page)).json()["results"][0]["author"]
    assert author == {"name": "Asha P.", "is_instructor": False}


def test_badge_on_a_lesson_comes_from_its_course(anon, page, teacher):
    lesson = LessonPage.objects.descendant_of(page).get()
    ref = {"content_type": ContentType.objects.get_for_model(LessonPage), "object_id": lesson.pk}
    add(teacher, ref)
    response = anon.get(f"/api/v1/engagement/lesson/{lesson.translation_key}/comments/")
    assert response.json()["results"][0]["author"]["is_instructor"] is True


def test_viewer_flag_shows_controls_only_to_the_right_people(
    api_teacher, api, anon, page, ref, learner, teacher
):
    add(learner, ref)
    for client, expected in ((api_teacher, True), (api, False), (anon, False)):
        assert client.get(url(page)).json()["results"][0]["viewer"]["can_moderate"] is expected
    assert api_teacher.get(f"/api/v1/engagement/course/{page.translation_key}/").json()[
        "can_moderate"
    ]


def test_pin_replaces_the_earlier_pin_and_comes_first(
    api_teacher, anon, page, ref, learner, with_2fa
):
    first = add(learner, ref, "First")
    second = add(learner, ref, "Second")
    assert api_teacher.put(f"/api/v1/comments/{first.pk}/pin/").json()["is_pinned"] is True
    assert api_teacher.put(f"/api/v1/comments/{second.pk}/pin/").status_code == 200
    first.refresh_from_db()
    assert first.is_pinned is False
    assert anon.get(url(page)).json()["pinned"]["id"] == second.pk
    assert api_teacher.delete(f"/api/v1/comments/{second.pk}/pin/").json()["is_pinned"] is False
    assert anon.get(url(page)).json()["pinned"] is None


def test_replies_and_non_visible_comments_cannot_be_pinned(api_teacher, ref, learner, with_2fa):
    top = add(learner, ref)
    reply = add(learner, ref, "Reply", parent=top)
    held = add(learner, ref, "Held", state="held")
    assert api_teacher.put(f"/api/v1/comments/{reply.pk}/pin/").status_code == 409
    assert api_teacher.put(f"/api/v1/comments/{held.pk}/pin/").status_code == 409


def test_mark_and_unmark_an_answer_on_a_reply(api_teacher, anon, page, ref, learner, with_2fa):
    top = add(learner, ref)
    reply = add(learner, ref, "Reply", parent=top)
    path = f"/api/v1/comments/{reply.pk}/instructor-answer/"
    assert api_teacher.put(path).json()["is_instructor_answer"] is True
    item = anon.get(url(page)).json()["results"][0]["replies"][0]
    assert item["is_instructor_answer"] is True
    assert api_teacher.delete(path).json()["is_instructor_answer"] is False


def test_hide_clears_a_pin_and_a_second_hide_conflicts(
    api_teacher, anon, page, ref, learner, with_2fa
):
    comment = add(learner, ref, is_pinned=True)
    assert api_teacher.post(f"/api/v1/comments/{comment.pk}/hide/").status_code == 204
    comment.refresh_from_db()
    assert (comment.state, comment.is_pinned) == ("hidden", False)
    assert anon.get(url(page)).json()["results"] == []
    response = api_teacher.post(f"/api/v1/comments/{comment.pk}/hide/")
    assert response.status_code == 409
    assert response.json()["code"] == "already_handled"


def test_another_courses_instructor_is_refused(api_teacher, learner, with_2fa):
    other_course = course("Other", "other-course", chapters=1, lessons=1, resource_lesson=False)
    other_course.course_instructors = [CourseInstructor(instructor=instructor("Someone Else"))]
    other_course.save()
    ref = {
        "content_type": ContentType.objects.get_for_model(CoursePage),
        "object_id": other_course.pk,
    }
    comment = add(learner, ref)
    for call in (
        api_teacher.put(f"/api/v1/comments/{comment.pk}/pin/"),
        api_teacher.put(f"/api/v1/comments/{comment.pk}/instructor-answer/"),
        api_teacher.post(f"/api/v1/comments/{comment.pk}/hide/"),
    ):
        assert call.status_code == 403
        assert call.json()["code"] == "forbidden"
    comment.refresh_from_db()
    assert comment.state == "visible"


def test_a_learner_is_refused(api, other, ref, with_2fa):
    comment = add(other, ref)
    assert api.post(f"/api/v1/comments/{comment.pk}/hide/").status_code == 403


def test_a_content_editor_is_refused(ref, learner):
    comment = add(learner, ref)
    client = staff_client("editor@example.com", roles.CONTENT_EDITOR)
    assert client.post(f"/api/v1/comments/{comment.pk}/hide/").status_code == 403


def test_instructor_without_2fa_is_told_to_confirm(api_teacher, ref, learner):
    comment = add(learner, ref)
    response = api_teacher.post(f"/api/v1/comments/{comment.pk}/hide/")
    assert response.status_code == 403
    assert response.json()["code"] == "staff_2fa_required"
    comment.refresh_from_db()
    assert comment.state == "visible"


def test_commenting_needs_no_2fa(api_teacher, page):
    assert api_teacher.post(url(page), {"text": "Hi"}, format="json").status_code == 201


def test_a_reviewer_with_2fa_acts_everywhere_for_real(ref, learner):
    comment = add(learner, ref)
    client = staff_client("reviewer@example.com", roles.REVIEWER)
    response = client.post(f"/api/v1/comments/{comment.pk}/hide/")
    assert response.status_code == 204
    entries = LogEntry.objects.get_for_object(comment)
    assert any(entry.actor and entry.actor.email == "reviewer@example.com" for entry in entries)
