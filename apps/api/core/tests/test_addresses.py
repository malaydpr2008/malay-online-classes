"""Addresses of one-language content (slice 018d, research R3, R6)."""

from __future__ import annotations

import pytest
from wagtail.models import Page

from core.addresses import address, clash, resolve
from courses.models import ChapterPage, LessonPage

from . import language_fixtures as build

pytestmark = pytest.mark.django_db


def _pk(page):
    assert page is not None
    return page.pk


@pytest.fixture(autouse=True)
def _site():
    build.ensure_site()


def test_address_of_english_and_its_hindi_version():
    about = Page.objects.get(slug="about")
    assert address(about) == "/about"
    privacy = Page.objects.get(slug="privacy", locale__language_code="en")
    hi_privacy = Page.objects.get(
        translation_key=privacy.translation_key, locale__language_code="hi"
    )
    assert address(privacy) == address(hi_privacy) == "/legal/privacy"


def test_homes_are_the_root_address():
    assert address(build.home("en")) == address(build.home("hi")) == "/"


def test_hindi_only_page_has_its_own_address():
    page = build.hindi_only_page()
    assert address(page) == "/hindi-sample"


def test_hindi_page_under_a_parent_with_another_hindi_slug_uses_the_parent_address():
    page = build.hindi_page_under_renamed_parent()
    assert address(page) == "/resources/worksheets"


def test_resolve_finds_each_kind():
    hindi = build.hindi_only_page()
    english = build.english_only_page()
    nested = build.hindi_page_under_renamed_parent()
    assert _pk(resolve("/hindi-sample")) == hindi.pk
    assert _pk(resolve("/english-sample")) == english.pk
    assert _pk(resolve("/resources/worksheets")) == nested.pk
    assert _pk(resolve("/")) == build.home("en").pk
    about = resolve("/about")
    assert about is not None and about.locale.language_code == "en"


def test_resolve_ignores_a_hindi_slug_that_is_not_the_address():
    build.hindi_page_under_renamed_parent()
    assert resolve("/sansadhan") is None
    assert resolve("/sansadhan/worksheets") is None


def test_resolve_prefers_english_on_the_same_slug():
    english = build.standard_page("en", "shared", "Shared")
    build.standard_page("hi", "shared", "साझा")  # a different item (not refused here: no form)
    assert _pk(resolve("/shared")) == english.pk


def test_resolve_hides_a_page_under_an_unpublished_own_language_parent():
    page = build.hindi_page_under_renamed_parent()
    page.get_parent().unpublish()
    assert resolve("/resources/worksheets") is None


def test_resolve_hindi_lead_when_english_version_unpublished():
    page = build.standard_page("en", "notes", "Notes")
    hi = build.ensure_translation(page, "hi", title="नोट्स")
    page.unpublish()
    found = resolve("/notes")
    assert found is not None and found.pk == hi.pk


def test_clash_between_items_in_the_two_trees():
    english = build.standard_page("en", "events", "Events")
    clashing = clash("events", build.home("hi"), None)
    assert clashing is not None and clashing.pk == english.pk


def test_no_clash_with_the_same_item():
    english = build.standard_page("en", "events", "Events")
    hi = build.ensure_translation(english, "hi", title="कार्यक्रम")
    assert clash("events", build.home("hi"), hi) is None


def test_no_clash_on_a_free_slug():
    assert clash("unused", build.home("hi"), None) is None


def test_course_clash_across_sections():
    build.english_only_course(slug="drawing-basics")
    found = clash("drawing-basics", build.courses_index("hi"), None)
    assert found is not None and found.slug == "drawing-basics"


def test_lesson_clash_within_the_course_union():
    pair = build.mixed_course()
    hi_chapter = ChapterPage.objects.child_of(pair["hi"]).order_by("path").last()
    found = clash("lesson-1-1", hi_chapter, LessonPage(locale=build.locale("hi")))
    assert found is not None and found.slug == "lesson-1-1"


def test_question_clash_across_answers_sections():
    from qa.models import AnswersIndexPage

    build.english_only_question(slug="add-fractions")
    hi_index = AnswersIndexPage.objects.get(locale__language_code="hi")
    assert clash("add-fractions", hi_index, None) is not None


def test_article_clash_across_blogs():
    from blog.models import BlogIndexPage

    build.english_only_article(slug="study-plan")
    hi_blog = BlogIndexPage.objects.get(locale__language_code="hi")
    assert clash("study-plan", hi_blog, None) is not None
