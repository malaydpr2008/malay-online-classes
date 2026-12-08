"""The guard: no public read loses content for language (slice 018d US4, FR-017, FR-018, SC-003).

For every registered public read (`core.public_reads.CASES`) and both reader languages, an
English-only and a Hindi-only item of the read's kind must both be returned, each shown in the only
language it exists in. Owner, 2026-12-08: "We can not afford to lose content for this dual language
issue."
"""

from __future__ import annotations

from typing import Any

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


def _params() -> list[Any]:
    params = []
    for case in CASES:
        for language in ("en", "hi"):
            marks = (
                [pytest.mark.xfail(strict=True, reason=f"fixed by {case.pending}")]
                if case.pending
                else []
            )
            params.append(pytest.param(case, language, id=f"{case.name}-{language}", marks=marks))
    return params


@pytest.mark.parametrize(("case", "language"), _params())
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
