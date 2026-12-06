"""Slice 018b US4 (research R9): every page and snippet form fills an empty slug, or the admin's own
Unicode proposal for a Hindi title, with a readable English one; a slug the person typed is kept."""

from typing import Any

import pytest
from django.contrib.auth import get_user_model
from wagtail.models import Locale, Page

from blog.models import ArticlePage, Author, BlogCategory
from blog.tests.factories import article, blog_index, blog_site
from cms.models import StandardPage
from core.slugs import ASCII_SLUG_MESSAGE, free_slug
from courses.models import ChapterPage, CoursePage, LearningPath, LessonPage, Subject, Tag
from courses.tests.factories import course, tag
from qa.models import QuestionPage
from qa.site_setup import ensure_answers_index

pytestmark = pytest.mark.django_db

TITLE = "पढ़ने की आदत"
SLUG = "padhne-ki-aadat"
WAGTAIL_PROPOSAL = "पढन-क-आदत"  # what the admin's script makes of the title: letters only


@pytest.fixture
def parents() -> dict[str, Page]:
    pages = blog_site()
    algebra = course()
    chapter = algebra.get_children().first()
    return {
        "standard": pages["home"],
        "course": pages["index"],
        "chapter": algebra,
        "lesson": chapter,
        "article": blog_index("en"),
        "question": ensure_answers_index(),
    }


@pytest.fixture
def admin() -> Any:
    return get_user_model().objects.create_superuser("slugs@x.com", "pw-slugs-2026")


PAGES: dict[str, type[Any]] = {
    "standard": StandardPage,
    "course": CoursePage,
    "chapter": ChapterPage,
    "lesson": LessonPage,
    "article": ArticlePage,
    "question": QuestionPage,
}
SNIPPETS: dict[str, tuple[type[Any], str]] = {
    "author": (Author, "name"),
    "category": (BlogCategory, "name"),
    "tag": (Tag, "name"),
    "subject": (Subject, "name"),
    "path": (LearningPath, "title"),
}


def page_form(kind: str, parents: dict[str, Page], admin: Any, **data: str) -> Any:
    model = PAGES[kind]
    form_class = model.get_edit_handler().get_form_class()
    return form_class(data, instance=model(), parent_page=parents[kind], for_user=admin)


def snippet_form(kind: str, admin: Any, instance: Any = None, **data: str) -> Any:
    model, source = SNIPPETS[kind]
    if "text" in data:
        data[source] = data.pop("text")
    form_class = model.get_edit_handler().get_form_class()
    instance = instance or model(locale=Locale.get_default())
    return form_class(data, instance=instance, for_user=admin)


@pytest.mark.parametrize("kind", PAGES)
@pytest.mark.parametrize("given", ["", WAGTAIL_PROPOSAL])
def test_a_hindi_title_gives_an_english_slug(kind, given, parents, admin):
    form = page_form(kind, parents, admin, title=TITLE, slug=given)
    assert form.data["slug"] == SLUG


@pytest.mark.parametrize("kind", PAGES)
def test_a_typed_slug_is_kept(kind, parents, admin):
    assert page_form(kind, parents, admin, title=TITLE, slug="my-own").data["slug"] == "my-own"
    # a Devanagari slug that isn't the title's is the person's: left for the usual message
    typed = page_form(kind, parents, admin, title=TITLE, slug="मेरा-पेज")
    assert typed.data["slug"] == "मेरा-पेज"


def test_a_taken_slug_gets_a_number(parents, admin):
    home = parents["standard"]
    home.add_child(instance=StandardPage(title="Taken", slug=SLUG))
    assert page_form("standard", parents, admin, title=TITLE, slug="").data["slug"] == f"{SLUG}-2"
    # lessons: free in the whole course, not just the chapter
    other_chapter = parents["chapter"].get_children().last()
    taken = other_chapter.get_children().first()
    lesson = page_form("lesson", parents, admin, title=taken.slug.replace("-", " "), slug="")
    assert lesson.data["slug"] == f"{taken.slug}-2"


def test_reserved_slugs_are_skipped(parents, admin):
    assert (
        page_form("standard", parents, admin, title="Courses", slug="").data["slug"] == "courses-2"
    )
    assert (
        page_form("article", parents, admin, title="Category", slug="").data["slug"] == "category-2"
    )
    article("Taken", "ganit")
    assert page_form("article", parents, admin, title="गणित", slug="").data["slug"] == "ganit-2"


def test_a_published_page_keeps_its_slug(parents, admin):
    page = parents["chapter"]  # the published course
    form_class = CoursePage.get_edit_handler().get_form_class()
    form = form_class(
        {"title": "बीजगणित", "slug": page.slug},
        instance=page,
        parent_page=page.get_parent(),
        for_user=admin,
    )
    assert form.data["slug"] == "algebra-basics"


@pytest.mark.parametrize("kind", SNIPPETS)
def test_snippet_slugs_follow_the_name(kind, admin):
    form = snippet_form(kind, admin, text=TITLE, slug="")
    assert form.data["slug"] == SLUG
    assert snippet_form(kind, admin, text="Board exam", slug="").data["slug"] == "board-exam"
    assert snippet_form(kind, admin, text=TITLE, slug="mine").data["slug"] == "mine"


def test_a_snippet_slug_is_free_in_its_language(admin):
    tag("Board exam", "board-exam")
    assert snippet_form("tag", admin, text="Board exam", slug="").data["slug"] == "board-exam-2"
    hindi = Tag(locale=Locale.objects.get(language_code="hi"))
    assert snippet_form("tag", admin, instance=hindi, text="Board exam", slug="").data["slug"] == (
        "board-exam"
    )


def test_a_typed_devanagari_snippet_slug_says_what_pages_say(admin):
    form = snippet_form("tag", admin, text="परीक्षा", slug="मेरा-टैग")
    assert not form.is_valid()
    assert form.errors["slug"] == [ASCII_SLUG_MESSAGE]


def test_a_hindi_named_tag_saves(admin):
    form = snippet_form("tag", admin, text="परीक्षा", slug="")
    assert form.is_valid(), form.errors
    assert form.save().slug == "pariksha"


def test_free_slug_fits_the_length():
    assert free_slug("abcdef", lambda slug: slug != "abcdef", 6) == "abcd-2"
    assert free_slug("abc", lambda slug: slug not in {"abc", "abc-2"}) == "abc-3"
