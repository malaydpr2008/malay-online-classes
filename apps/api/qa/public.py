"""What Visitors may see (FR-004, FR-006, research R3). The API reads Questions only here.

Public Question = live English QuestionPage under the live answers section, with a playable video.
Translations are served from the English source, like courses (courses/public.py).
"""

from __future__ import annotations

from django.db.models import QuerySet

from cms.paths import DEFAULT_LANGUAGE
from courses.public import PLAYABLE_VIDEO

from .models import AnswersIndexPage, QuestionPage


def answers_index() -> AnswersIndexPage | None:
    return AnswersIndexPage.objects.live().filter(locale__language_code=DEFAULT_LANGUAGE).first()


def public_questions() -> QuerySet[QuestionPage]:
    """Scheduled publishing and workflows bypass the form's video check; this rule doesn't."""
    index = answers_index()
    if index is None:
        return QuestionPage.objects.none()
    return (
        QuestionPage.objects.live()
        .child_of(index)
        .filter(locale__language_code=DEFAULT_LANGUAGE)
        .filter(PLAYABLE_VIDEO)
    )


def public_question(slug: str) -> QuestionPage | None:
    return public_questions().filter(slug=slug).select_related("subject", "video").first()


def english_source(page: QuestionPage) -> QuestionPage | None:
    if page.locale.language_code == DEFAULT_LANGUAGE:
        return page
    return QuestionPage.objects.filter(
        translation_key=page.translation_key, locale__language_code=DEFAULT_LANGUAGE
    ).first()


def is_public(page: QuestionPage) -> bool:
    source = english_source(page)
    return source is not None and public_questions().filter(pk=source.pk).exists()


def question_path(page: QuestionPage) -> str:
    """Locale-free path; the English slug names the Question in every language."""
    source = english_source(page) or page
    return f"/answers/{source.slug}"
