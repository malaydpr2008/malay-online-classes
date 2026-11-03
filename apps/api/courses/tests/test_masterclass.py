"""Masterclasses (004 US4, FR-023/FR-024, research R9): rules, public path, endpoint, redirects."""

import pytest
from django.core.exceptions import ValidationError
from django.test import Client

from courses.models import ChapterPage, LessonPage
from courses.paths import course_path, lesson_path

from .factories import course, ready_video, site, video_lesson

pytestmark = pytest.mark.django_db


@pytest.fixture
def masterclass():
    site()
    page = course("Thinking in algebra", "thinking-in-algebra", chapters=0, format="masterclass")
    chapter = ChapterPage(title="Masterclass", slug="masterclass")
    page.add_child(instance=chapter)
    chapter.save_revision().publish()
    markers = [("marker", {"time": 0, "label": "Why"}), ("marker", {"time": 300, "label": "How"})]
    video_lesson(chapter, ready_video(duration=1800), slug="full-session", markers=markers)
    page.refresh_from_db()
    return page


def test_one_chapter_and_one_lesson_only(masterclass):
    with pytest.raises(ValidationError, match="exactly one chapter"):
        masterclass.add_child(instance=ChapterPage(title="Second", slug="second"))
    chapter = ChapterPage.objects.child_of(masterclass).get()
    with pytest.raises(ValidationError):
        chapter.add_child(instance=LessonPage(title="Two", slug="two", kind="video",
                                              video=ready_video()))  # fmt: skip
    with pytest.raises(ValidationError):
        chapter.add_child(instance=LessonPage(title="Notes", slug="notes", kind="article"))


def test_public_path_is_the_masterclass_page(masterclass):
    lesson = LessonPage.objects.get(slug="full-session")
    assert course_path(masterclass) == "/masterclass/thinking-in-algebra"
    assert lesson_path(lesson) == "/masterclass/thinking-in-algebra"


def test_masterclass_is_public_and_cards_link_to_it(masterclass):
    cards = Client().get("/api/v1/courses/", {"format": "masterclass"}).json()["results"]
    assert [card["path"] for card in cards] == ["/masterclass/thinking-in-algebra"]


def test_masterclass_endpoint(masterclass):
    body = Client().get("/api/v1/masterclasses/thinking-in-algebra/").json()
    assert body["course"]["title"] == "Thinking in algebra"
    assert body["lesson"]["slug"] == "full-session"
    assert [m["label"] for m in body["lesson"]["video"]["markers"]] == ["Why", "How"]


def test_series_courses_are_not_masterclasses(masterclass):
    course("Algebra basics", "algebra-basics", chapters=1)
    assert Client().get("/api/v1/masterclasses/algebra-basics/").status_code == 404
    assert Client().get("/api/v1/masterclasses/nope/").status_code == 404


def test_masterclass_without_a_playable_video_is_hidden(masterclass):
    lesson = LessonPage.objects.get(slug="full-session")
    lesson.video.stream_path = ""
    lesson.video.status = "processing"
    lesson.video.save()
    assert Client().get("/api/v1/masterclasses/thinking-in-algebra/").status_code == 404


def test_rename_redirects_to_the_new_masterclass_path(masterclass):
    masterclass.slug = "algebraic-thinking"
    masterclass.save_revision().publish()
    resolved = Client().get("/api/v1/redirects/resolve/",
                            {"path": "/masterclass/thinking-in-algebra"}).json()  # fmt: skip
    assert resolved["to"] == "/masterclass/algebraic-thinking"
