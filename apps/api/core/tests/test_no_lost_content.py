"""The guard: no public read loses content for language (slice 018d US4, FR-017, FR-018, SC-003).

For every registered public read (`core.public_reads.CASES`) and both reader languages, an
English-only and a Hindi-only item of the read's kind must both be returned, each shown in the only
language it exists in. Owner, 2026-12-08: "We can not afford to lose content for this dual language
issue."
"""

from __future__ import annotations

import pytest
from django.test import Client

from core.public_reads import CASES, Case
from courses.tests.factories import subject as english_subject

from . import language_fixtures as build

pytestmark = pytest.mark.django_db


def _items(kind: str) -> dict[str, str]:
    """{language the item exists in: identity the read reports}."""
    build.ensure_site()
    build.courses_index("hi")
    if kind == "page":
        build.english_only_page()
        build.hindi_only_page()
        return {"en": "/english-sample", "hi": "/hindi-sample"}
    if kind == "course":
        build.english_only_course()
        build.hindi_only_course()
        return {"en": "english-only-course", "hi": "hindi-sample-course"}
    if kind == "lesson":
        build.english_only_course()
        build.hindi_only_course()
        return {"en": "english-only-course/lesson-1-1", "hi": "hindi-sample-course/pehla-path"}
    if kind == "masterclass":
        _english_masterclass()
        build.hindi_only_course("hindi-masterclass", format="masterclass")
        return {"en": "english-masterclass", "hi": "hindi-masterclass"}
    if kind == "subject":
        build.hindi_only_subject()
        english_subject("English subject", "english-subject")
        return {"en": "english-subject", "hi": "kala"}
    if kind == "path":
        english = build.english_only_course()
        hindi = build.hindi_only_course()
        build.learning_path("en", "english-path", [english])
        build.hindi_only_learning_path([hindi])
        return {"en": "english-path", "hi": "hindi-path"}
    if kind == "legal":
        build.legal_page("en", "english-terms", "Terms (English only)")
        build.legal_page("hi", "hindi-terms", "नियम (केवल हिंदी)")
        return {"en": "/english-terms", "hi": "/hindi-terms"}
    if kind == "article":
        build.english_only_article()
        build.hindi_only_article()
        return {"en": "english-only-article", "hi": "hindi-sample-article"}
    if kind == "instructor":
        from courses.tests.factories import instructor

        instructor("Asha Verma")
        build.hindi_only_instructor()
        return {"en": "Asha Verma", "hi": "सीमा शर्मा"}
    if kind == "question":
        build.english_only_question()
        build.hindi_only_question()
        return {"en": "english-only-question", "hi": "hindi-sample-question"}
    raise AssertionError(f"no one-language items for kind {kind!r}")


def _english_masterclass() -> None:
    from courses.models import ChapterPage
    from courses.tests.factories import course, ready_video, video_lesson

    master = course("English masterclass", "english-masterclass", chapters=0, format="masterclass")
    chapter = ChapterPage(title="Masterclass", slug="masterclass")
    master.add_child(instance=chapter)
    chapter.save_revision().publish()
    video_lesson(chapter, ready_video())
    master.save_revision().publish()


@pytest.mark.parametrize(
    ("case", "language"),
    [pytest.param(c, lang, id=f"{c.name}-{lang}") for c in CASES for lang in ("en", "hi")],
)
def test_public_read_keeps_both_languages(case: Case, language: str) -> None:
    items = _items(case.kind)
    shown = case.read(Client(), language, list(items.values()))
    for exists_in, identity in items.items():
        assert identity in shown, (
            f"{case.name}: a {case.kind} that exists only in {exists_in!r} is missing for "
            f"{language!r} readers"
        )
        if shown[identity] is not None:
            assert shown[identity] == exists_in, (
                f"{case.name}: {identity} is shown as {shown[identity]!r}, "
                f"but it exists only in {exists_in!r}"
            )


# ── nothing public escapes the registry ──────────────────────────────────────────────────────

# Public GET endpoints that serve no listable content, with the reason (permanent entries only).
NOT_CONTENT: dict[str, str] = {
    "health-liveness": "process health",
    "health-readiness": "service health",
    "me-session": "who is signed in",
    "auth-site": "the name of a site registered for the shared sign-in (slice 026g); not content",
    "me-page-edit-link": "a staff link for one page id (404 for everyone else)",
    "cms-site": "header, footer and settings that editors place; no content list",
    "cms-preview": "a draft, by signed token (preview tests cover every page type)",
    "cms-saved-block-preview": "a saved block, by signed token",
    "videos-embed": "one video by token; the content that holds it decides visibility",
    "redirects-resolve": "old addresses; the target is resolved by the reads above",
    "seo-sitemap": "the list of sitemap sections; each section is a case",
    "comment": "one comment by id; threads hang off content anchors (engagement cases)",
    "comment-replies": "replies of one comment by id (engagement cases)",
    "setu-centre": "which institute is Shreeji Tutorials' own centre (slice 026c); no page content",
    "setu-open": "one institute by its address, in the words it wrote; same for both languages",
    "setu-open-picture": "a picture of a published institute page by number",
    "check": "five facts about one printed paper by its code; the same in both languages",
}

# Page types that are single pages `setup_site` creates in both languages (research R9).
ALWAYS_BILINGUAL: dict[str, str] = {
    "wagtailcore.Page": "the tree root, never served",
    "cms.HomePage": "the site root, created in both languages",
    "courses.CoursesIndexPage": "the courses section, one per language",
    "qa.AnswersIndexPage": "the Answers section, one per language",
    "blog.BlogIndexPage": "the blog, one per language",
    "institute.InstitutePage": "the Shreeji Tutorials page, created in both languages",
    "institute.InstituteGalleryPage": "its gallery, created in both languages",
    "donations.DonatePage": "the single donate page, created in both languages",
}

# Page types the registry builds one-language items for, by case kind.
COVERED_PAGE_TYPES: dict[str, str] = {
    "cms.StandardPage": "page",
    "cms.LegalPage": "legal",
    "courses.CoursePage": "course",
    "courses.ChapterPage": "lesson",  # the guard's lessons sit in one-language chapters
    "courses.LessonPage": "lesson",
    "qa.QuestionPage": "question",
    "blog.ArticlePage": "article",
}


def test_every_public_endpoint_is_registered_or_explained() -> None:
    from .url_walk import public_get_endpoints

    registered = {name for case in CASES for name in case.endpoints}
    missing = sorted(
        f"{name} ({route})"
        for name, route in public_get_endpoints().items()
        if name not in registered and name not in NOT_CONTENT
    )
    assert not missing, (
        "public GET endpoints with no no-lost-content case (register them in "
        f"core/public_reads.py, or explain them in NOT_CONTENT): {missing}"
    )


def test_not_content_has_no_stale_entries() -> None:
    from .url_walk import public_get_endpoints

    public = public_get_endpoints()
    assert not sorted(set(NOT_CONTENT) - set(public))


def test_every_page_type_has_one_language_items_or_is_always_bilingual() -> None:
    from wagtail.models import get_page_models

    kinds = {case.kind for case in CASES}
    for model in get_page_models():
        if model._meta.abstract:
            continue
        label = f"{model._meta.app_label}.{model.__name__}"
        if label in ALWAYS_BILINGUAL:
            continue
        assert label in COVERED_PAGE_TYPES, (
            f"{label}: add one-language fixtures and cases to the guard, or list it in "
            "ALWAYS_BILINGUAL with the reason"
        )
        kind = COVERED_PAGE_TYPES[label]
        assert kind in kinds, f"{label}: no case reads kind {kind!r}"
