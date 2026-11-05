"""The instructor's email (FR-025): once, in their language, and never in the way of a post."""

from unittest.mock import patch

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import mail

from cms.models import SiteSettings
from courses.models import CourseInstructor
from courses.tests.factories import course, site
from engagement import services
from engagement.models import Comment
from engagement.tasks import notify_instructors

pytestmark = pytest.mark.django_db


@pytest.fixture
def page():
    site()
    return course(chapters=1, lessons=1, resource_lesson=False)


@pytest.fixture
def teacher(page):
    user = get_user_model().objects.create_user(
        email="teacher@example.com", password="x-Pass-12345", full_name="Asha Verma"
    )
    person = CourseInstructor.objects.get(page=page).instructor
    person.user = user
    person.save()
    return user


def post(client, page, text="A good question", **extra):
    return client.post(
        f"/api/v1/engagement/course/{page.translation_key}/comments/",
        {"text": text, **extra},
        format="json",
    )


def test_one_email_with_the_excerpt_and_a_link(
    api, page, teacher, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        pk = post(api, page).json()["id"]
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == ["teacher@example.com"]
    assert message.subject == f"New comment on {page.title}"
    assert "A good question" in message.body
    assert "Priya S." in message.body
    assert "Priya Sharma" not in message.body
    assert f"{settings.SITE_URL}/courses/{page.slug}#comment-{pk}" in message.body


def test_replies_notify_too(api, page, teacher, django_capture_on_commit_callbacks):
    top = post(api, page).json()["id"]
    mail.outbox.clear()
    with django_capture_on_commit_callbacks(execute=True):
        post(api, page, "Another", parent=top)
    assert len(mail.outbox) == 1


def test_hindi_for_a_hindi_speaking_instructor(
    api, page, teacher, django_capture_on_commit_callbacks
):
    teacher.preferred_language = "hi"
    teacher.save()
    with django_capture_on_commit_callbacks(execute=True):
        post(api, page)
    message = mail.outbox[0]
    assert "नई टिप्पणी" in message.subject
    assert "/hi/courses/" in message.body


def test_html_in_a_comment_is_not_escaped_or_rendered(
    api, page, teacher, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        post(api, page, "if a < b & c")
    assert "if a < b & c" in mail.outbox[0].body


def test_no_email_to_the_author(page, teacher, django_capture_on_commit_callbacks):
    from rest_framework.test import APIClient

    client = APIClient()
    client.force_authenticate(teacher)
    with django_capture_on_commit_callbacks(execute=True):
        post(client, page)
    assert mail.outbox == []


def test_no_linked_account_sends_nothing(api, page, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        assert post(api, page).status_code == 201
    assert mail.outbox == []


def test_held_comment_waits_and_approval_sends_it(
    api, other, page, teacher, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        pk = post(api, page, "you bitch").json()["id"]
    assert mail.outbox == []
    with django_capture_on_commit_callbacks(execute=True):
        services.approve(pk, other)
    assert len(mail.outbox) == 1


def test_pre_moderated_comment_notifies_on_approval_only(
    api, other, page, teacher, django_capture_on_commit_callbacks
):
    settings_row = SiteSettings.load()
    settings_row.premoderate_new_accounts = True
    settings_row.save()
    with django_capture_on_commit_callbacks(execute=True):
        pk = post(api, page).json()["id"]
    assert mail.outbox == []
    with django_capture_on_commit_callbacks(execute=True):
        services.approve(pk, other)
    assert len(mail.outbox) == 1


def test_an_edit_never_sends_again(api, page, teacher, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        pk = post(api, page).json()["id"]
        api.patch(f"/api/v1/comments/{pk}/", {"text": "Better"}, format="json")
    assert len(mail.outbox) == 1


def test_cleaning_up_a_held_comment_sends_once(
    api, page, teacher, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        pk = post(api, page, "you bitch").json()["id"]
        api.patch(f"/api/v1/comments/{pk}/", {"text": "you are kind"}, format="json")
    assert len(mail.outbox) == 1


def test_running_the_task_twice_sends_once(api, page, teacher):
    pk = post(api, page).json()["id"]
    mail.outbox.clear()
    notify_instructors(pk)
    notify_instructors(pk)
    assert len(mail.outbox) == 1


def test_a_comment_removed_before_sending_sends_nothing(api, page, teacher):
    pk = post(api, page).json()["id"]
    Comment.objects.filter(pk=pk).update(state="hidden")
    assert notify_instructors(pk) == 0


def test_broker_failure_does_not_fail_the_post(
    api, page, teacher, django_capture_on_commit_callbacks
):
    target = "engagement.services.notify_instructors.delay"
    with (
        patch(target, side_effect=OSError("broker down")) as delay,
        django_capture_on_commit_callbacks(execute=True),
    ):
        response = post(api, page)
    assert response.status_code == 201
    assert delay.called
    assert Comment.objects.filter(pk=response.json()["id"]).exists()
