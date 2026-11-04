"""Saving courses and lessons (US5, FR-025, FR-027)."""

import pytest
from rest_framework.test import APIClient

from courses.models import LessonPage
from courses.tests.factories import course, site
from learning.models import Bookmark

pytestmark = pytest.mark.django_db

LIST = "/api/v1/me/bookmarks/"


def url(kind, page):
    return f"{LIST}{kind}/{page.translation_key}/"


@pytest.fixture
def page():
    site()
    return course(chapters=1, lessons=2)


@pytest.fixture
def lesson(page):
    return LessonPage.objects.descendant_of(page).filter(slug="lesson-1-1").get()


def keys(api):
    return [row["key"] for row in api.get(LIST).json()["results"]]


def test_save_and_unsave_a_course_and_a_lesson(api, page, lesson):
    assert api.put(url("course", page)).json() == {"saved": True}
    assert api.put(url("lesson", lesson)).json() == {"saved": True}
    body = api.get(LIST).json()
    assert body["count"] == 2
    newest, oldest = body["results"]
    assert newest["type"] == "lesson" and newest["lesson"]["path"].endswith("/lesson-1-1")
    assert newest["course"]["slug"] == page.slug
    assert oldest["type"] == "course" and oldest["lesson"] is None
    assert api.delete(url("lesson", lesson)).json() == {"saved": False}
    assert keys(api) == [str(page.translation_key)]


def test_saving_twice_keeps_one(api, page):
    api.put(url("course", page))
    assert api.put(url("course", page)).status_code == 200
    assert Bookmark.objects.count() == 1
    api.delete(url("course", page))
    assert api.delete(url("course", page)).status_code == 200


def test_course_progress_says_what_is_saved(api, page, lesson):
    detail = f"/api/v1/me/progress/courses/{page.translation_key}/"
    assert api.get(detail).json()["saved"] is False
    api.put(url("course", page))
    api.put(url("lesson", lesson))
    body = api.get(detail).json()
    assert body["saved"] is True and body["saved_lessons"] == [str(lesson.translation_key)]


def test_non_public_items_cannot_be_saved(api, lesson):
    lesson.unpublish()
    assert api.put(url("lesson", lesson)).status_code == 404
    assert not Bookmark.objects.exists()


def test_unknown_type_is_a_404(api, page):
    assert api.put(f"{LIST}video/{page.translation_key}/").status_code == 404


def test_unpublished_items_are_left_out_and_return(api, page, lesson):
    api.put(url("course", page))
    api.put(url("lesson", lesson))
    page.unpublish()
    assert keys(api) == []
    assert Bookmark.objects.count() == 2
    page.save_revision().publish()
    assert len(keys(api)) == 2


def test_an_unpublished_item_can_still_be_removed(api, page):
    api.put(url("course", page))
    page.unpublish()
    api.delete(url("course", page))
    assert not Bookmark.objects.exists()


def test_deleting_a_page_removes_its_bookmarks(api, page, lesson):
    api.put(url("lesson", lesson))
    lesson.delete()
    assert not Bookmark.objects.exists()


def test_saved_items_are_private(api, other, page):
    api.put(url("course", page))
    client = APIClient()
    client.force_authenticate(other)
    assert client.get(LIST).json()["results"] == []


def test_anonymous_is_refused(page):
    client = APIClient()
    assert client.put(url("course", page)).status_code in (401, 403)
    assert client.get(LIST).status_code in (401, 403)


def test_paging(api):
    site()
    for index in range(13):
        api.put(url("course", course(slug=f"c{index}", title=f"C{index}", chapters=1, lessons=1)))
    first = api.get(LIST).json()
    assert len(first["results"]) == 12 and first["next_page"] == 2
    assert len(api.get(LIST, {"page": 2}).json()["results"]) == 1
