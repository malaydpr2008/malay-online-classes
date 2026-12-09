"""Every page type previews with its own layout (slice 018d US3, FR-014 to FR-016, research R10)."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

import pytest
from django.core.management import call_command
from django.test import Client
from wagtail.models import Page, get_page_models

from cms import preview_builders
from core.tests import language_fixtures as build

pytestmark = pytest.mark.django_db
URL = "/api/v1/cms/preview/"
DRAFT = "Unsaved draft title 018d"


@pytest.fixture(autouse=True)
def _site(settings) -> None:
    settings.CMS_REVALIDATE_SECRET = ""
    build.ensure_site()
    call_command("setup_site", verbosity=0)
    build.ensure_blogs()


def _first(model_path: str) -> Callable[[], Page]:
    def make() -> Page:
        app, name = model_path.split(".")
        from django.apps import apps

        found = apps.get_model(app, name).objects.filter(locale__language_code="en").first()
        assert found is not None, f"setup_site made no {model_path}"
        return found

    return make


def _course() -> Page:
    from courses.tests.factories import course

    return course(chapters=1, lessons=2, resource_lesson=False, slug="preview-course")


def _chapter() -> Page:
    from courses.models import ChapterPage

    return ChapterPage.objects.child_of(_course()).first()


def _lesson() -> Page:
    from courses.models import LessonPage

    return LessonPage.objects.descendant_of(_course()).order_by("path").first()


def _question() -> Page:
    from qa.tests.factories import question

    return question("How do I preview a Question?", "preview-question")


def _article() -> Page:
    from blog.tests.factories import article

    return article("How to preview an article", "preview-article")


# page type → (a stored page of that type, the preview's expected kind)
FACTORIES: dict[str, tuple[Callable[[], Page], str]] = {
    "cms.HomePage": (_first("cms.HomePage"), "page"),
    "cms.StandardPage": (lambda: build.standard_page("en", "preview-page", "Preview"), "page"),
    "cms.LegalPage": (_first("cms.LegalPage"), "page"),
    "institute.InstitutePage": (_first("institute.InstitutePage"), "page"),
    "institute.InstituteGalleryPage": (_first("institute.InstituteGalleryPage"), "page"),
    "donations.DonatePage": (_first("donations.DonatePage"), "page"),
    "blog.BlogIndexPage": (_first("blog.BlogIndexPage"), "page"),
    "blog.ArticlePage": (_article, "article"),
    "courses.CoursesIndexPage": (_first("courses.CoursesIndexPage"), "courses_index"),
    "courses.CoursePage": (_course, "course"),
    "courses.ChapterPage": (_chapter, "course"),
    "courses.LessonPage": (_lesson, "lesson"),
    "qa.AnswersIndexPage": (_first("qa.AnswersIndexPage"), "answers_index"),
    "qa.QuestionPage": (_question, "question"),
}


def _label(model: type[Page]) -> str:
    return f"{model._meta.app_label}.{model.__name__}"


def preview(page: Page) -> Any:
    token = page.create_page_preview().token
    return Client().get(URL, {"content_type": page.get_content_type_str(), "token": token})


def _quiet(data: Any) -> None:
    """No like count and no open discussion anywhere in a preview payload."""
    if isinstance(data, dict):
        for key, value in data.items():
            if key == "allow_comments":
                assert value is False
            if key == "like_count" and value is not None:
                raise AssertionError("a preview carries a like count")
            _quiet(value)
    elif isinstance(data, list):
        for value in data:
            _quiet(value)


def test_every_page_type_has_a_factory_and_a_builder() -> None:
    models = [model for model in get_page_models() if model is not Page]
    missing = [_label(model) for model in models if _label(model) not in FACTORIES]
    assert not missing, f"add these page types to FACTORIES (and a preview builder): {missing}"
    unbuilt = [_label(model) for model in models if preview_builders.builder_for(model) is None]
    assert not unbuilt, f"no preview builder for: {unbuilt}"


@pytest.mark.parametrize("label", sorted(FACTORIES))
def test_each_type_previews_its_draft(label: str) -> None:
    make, kind = FACTORIES[label]
    page = make().specific
    page.title = DRAFT
    response = preview(page)
    assert response.status_code == 200, (label, response.content[:300])
    assert response["Cache-Control"] == "no-store"
    data = response.json()
    assert data["kind"] == kind
    text = json.dumps(data, ensure_ascii=False)
    if label != "courses.ChapterPage":  # the chapter's title is checked below
        assert DRAFT in text, f"{label}: the draft title is not in the preview"
    _quiet(data)


def test_chapter_previews_as_its_course_with_the_draft_title() -> None:
    chapter = _chapter()
    chapter.title = "Draft chapter title"
    data = preview(chapter).json()
    assert data["kind"] == "course"
    assert [c["title"] for c in data["course"]["chapters"]] == ["Draft chapter title"]


def test_unsaved_new_lesson_and_question_preview() -> None:
    from courses.models import ChapterPage, LessonPage
    from qa.models import AnswersIndexPage, QuestionPage
    from videos.models import VideoAsset

    chapter = _chapter()
    lesson = LessonPage(title="Brand new lesson", slug="brand-new-lesson", locale=chapter.locale)
    lesson.depth = chapter.depth + 1  # what Wagtail's preview-on-create does
    last = chapter.get_last_child()
    lesson.path = last._inc_path() if last else lesson._get_path(chapter.path, lesson.depth, 1)
    response = preview(lesson)
    assert response.status_code == 200, response.content[:300]
    data = response.json()["lesson"]
    assert data["lesson"]["title"] == "Brand new lesson"
    assert data["total"] == 3 and data["position"] == 3
    assert isinstance(chapter, ChapterPage)

    existing = _question()
    index = AnswersIndexPage.objects.get(locale__language_code="en")
    question = QuestionPage(
        title="A brand new Question", slug="brand-new-question", locale=index.locale,
        question="Why?", subject=existing.subject, video=VideoAsset.objects.first(),
    )  # fmt: skip
    question.depth = index.depth + 1
    question.path = index.get_last_child()._inc_path()
    response = preview(question)
    assert response.status_code == 200, response.content[:300]
    assert response.json()["question"]["title"] == "A brand new Question"


def test_draft_lesson_in_a_draft_chapter_of_a_draft_course() -> None:
    from courses.models import ChapterPage, CoursePage, LessonPage

    course = _course()
    chapter = ChapterPage.objects.child_of(course).get()
    lesson = LessonPage.objects.child_of(chapter).order_by("path").last()
    assert isinstance(course, CoursePage) and lesson is not None
    course.unpublish()
    chapter.refresh_from_db()
    chapter.unpublish()
    lesson.refresh_from_db()
    lesson.title = "Draft lesson, draft parents"
    response = preview(lesson)
    assert response.status_code == 200, response.content[:300]
    assert response.json()["lesson"]["lesson"]["title"] == "Draft lesson, draft parents"


def test_a_failing_builder_answers_unavailable_and_logs(monkeypatch, caplog) -> None:
    def broken(page: Any, language: str) -> Any:
        raise RuntimeError("secret detail")

    monkeypatch.setattr(preview_builders, "_question", broken)
    page = _question()
    with caplog.at_level(logging.ERROR, logger="cms.views"):
        response = preview(page)
    assert response.status_code == 409
    assert response.json() == {"detail": "preview_unavailable"}
    assert "secret detail" not in response.content.decode()
    records = [r for r in caplog.records if r.name == "cms.views" and r.levelno == logging.ERROR]
    assert len(records) == 1
    assert str(page.pk) in records[0].getMessage()
    assert "QuestionPage" in records[0].getMessage()


def test_expired_token_still_answers_expired() -> None:
    page = _question()
    response = Client().get(
        URL, {"content_type": page.get_content_type_str(), "token": "forged:token"}
    )
    assert response.status_code == 404 and response.json()["detail"] == "preview_expired"
