"""Progress and saved items are in the export and leave with the account (FR-027, SC-008)."""

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.privacy import export_payload
from courses.models import LessonPage
from courses.tests.factories import course, site
from learning.models import Bookmark, LessonProgress

pytestmark = pytest.mark.django_db


@pytest.fixture
def page():
    site()
    return course(chapters=1, lessons=1, resource_lesson=False)


def test_export_contains_progress_and_bookmarks(api, learner, page):
    lesson = LessonPage.objects.descendant_of(page).get()
    LessonProgress.objects.create(
        user=learner, lesson=lesson, position=7, percent=40, last_touched_at=timezone.now()
    )
    api.put(f"/api/v1/me/bookmarks/course/{page.translation_key}/")
    payload = export_payload(learner)
    assert payload["format_version"] == 10
    assert payload["learning"]["progress"][0]["lesson"] == lesson.title
    assert payload["learning"]["progress"][0]["percent"] == 40
    assert payload["learning"]["bookmarks"][0]["title"] == page.title


def test_export_includes_records_of_unpublished_content(learner, page):
    lesson = LessonPage.objects.descendant_of(page).get()
    LessonProgress.objects.create(user=learner, lesson=lesson, last_touched_at=timezone.now())
    lesson.unpublish()
    assert len(export_payload(learner)["learning"]["progress"]) == 1


def test_purging_the_account_leaves_nothing(learner, page):
    lesson = LessonPage.objects.descendant_of(page).get()
    LessonProgress.objects.create(user=learner, lesson=lesson, last_touched_at=timezone.now())
    client = APIClient()
    client.force_authenticate(learner)
    client.put(f"/api/v1/me/bookmarks/lesson/{lesson.translation_key}/")
    assert Bookmark.objects.filter(user=learner).exists()
    learner.delete()  # what the daily purge does (accounts.privacy.purge_deleted_accounts)
    assert not LessonProgress.objects.exists()
    assert not Bookmark.objects.exists()
