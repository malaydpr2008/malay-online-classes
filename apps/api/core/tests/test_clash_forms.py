"""Two items can't share an address across the language trees (slice 018d US1, FR-005, research
R6): the admin forms refuse the slug with `CLASH_MESSAGE`; an item's own other-language version may
use the same slug."""

from __future__ import annotations

from typing import Any

import pytest
from django.contrib.auth import get_user_model
from wagtail.blocks.base import BlockWidget
from wagtail.models import Page

from blog.models import ArticlePage
from cms.models import StandardPage
from cms.site_setup import ensure_translation
from core.addresses import CLASH_MESSAGE
from courses.models import ChapterPage, CoursePage, LessonPage

from . import language_fixtures as build

pytestmark = pytest.mark.django_db

CLASH = CLASH_MESSAGE.split(":")[0]  # "Another page already uses this address"


@pytest.fixture
def admin() -> Any:
    build.ensure_site()
    return get_user_model().objects.create_superuser("clash@x.com", "pw-clash-2026")


def bound_data(form_class: Any, instance: Page, parent: Page, admin: Any, **data: str) -> dict:
    """The posted fields plus empty StreamField and inline-formset management data, so the form
    validates as far as its `clean()` (where the address check lives)."""
    blank = form_class(instance=instance, parent_page=parent, for_user=admin)
    posted: dict[str, str] = dict(data)
    for name, field in blank.fields.items():
        if isinstance(field.widget, BlockWidget):
            posted.setdefault(f"{name}-count", "0")
    for formset in blank.formsets.values():
        for suffix, value in (("TOTAL", "0"), ("INITIAL", "0"), ("MIN_NUM", "0"),
                              ("MAX_NUM", "1000")):  # fmt: skip
            posted[f"{formset.prefix}-{suffix}_FORMS"] = value
    return posted


def slug_errors(model: type[Page], parent: Page, admin: Any, instance: Page | None = None,
                **data: str) -> list[str]:  # fmt: skip
    form_class = model.get_edit_handler().get_form_class()
    instance = instance or model()
    posted = bound_data(form_class, instance, parent, admin, **data)
    form = form_class(posted, instance=instance, parent_page=parent, for_user=admin)
    form.is_valid()
    return [str(error) for error in form.errors.get("slug", [])]


def test_standard_page_refuses_the_slug_of_a_hindi_only_page(admin) -> None:
    build.hindi_only_page()
    errors = slug_errors(StandardPage, build.home("en"), admin, title="Sample", slug="hindi-sample")
    assert any(CLASH in error and "केवल हिंदी पेज" in error for error in errors)


def test_hindi_page_refuses_the_slug_of_an_english_only_page(admin) -> None:
    build.english_only_page()
    errors = slug_errors(StandardPage, build.home("hi"), admin, title="नमूना", slug="english-sample")
    assert any(CLASH in error for error in errors)


def test_course_refuses_the_slug_of_a_hindi_only_course(admin) -> None:
    build.hindi_only_course()
    index = build.courses_index("en")
    errors = slug_errors(CoursePage, index, admin, title="Course", slug="hindi-sample-course")
    assert any(CLASH in error for error in errors)


def test_lesson_refuses_the_slug_of_a_lesson_in_the_other_version_of_its_course(admin) -> None:
    mixed = build.mixed_course()
    chapter = ChapterPage.objects.child_of(mixed["en"]).order_by("path").first()
    assert chapter is not None
    errors = slug_errors(LessonPage, chapter, admin, title="Middle", slug="beech-ka-path")
    assert any(CLASH in error for error in errors)


def test_article_refuses_the_slug_of_the_other_blogs_article(admin) -> None:
    from blog.models import BlogIndexPage

    build.hindi_only_article()
    blog = BlogIndexPage.objects.get(locale__language_code="en")
    errors = slug_errors(ArticlePage, blog, admin, title="Article", slug="hindi-sample-article")
    assert errors  # the blog's own check (blog.paths.slug_taken), which covers both blogs


def test_the_items_own_other_language_version_may_share_the_slug(admin) -> None:
    english = build.standard_page("en", "shared-slug", "Shared")
    hindi = ensure_translation(english, "hi", title="साझा")
    errors = slug_errors(StandardPage, build.home("hi"), admin, instance=hindi,
                         title="साझा", slug="shared-slug")  # fmt: skip
    assert not any(CLASH in error for error in errors)


def test_free_slug_steers_clear_of_the_other_tree(admin) -> None:
    build.hindi_only_page()
    form_class = StandardPage.get_edit_handler().get_form_class()
    form = form_class({"title": "Hindi sample", "slug": ""}, instance=StandardPage(),
                      parent_page=build.home("en"), for_user=admin)  # fmt: skip
    assert form.data["slug"] == "hindi-sample-2"
