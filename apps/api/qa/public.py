"""What Visitors may see (FR-004, FR-006, research R3). The API reads Questions only here.

Public Question = a live QuestionPage under a live Answers section of its own language, with a
playable video. One row per Question (`core.languages.lead`): the English version when it is
public, otherwise the version that exists (slice 018d: a Question written only in Hindi is public
in both languages). Readers get their own language's version where it exists, like courses.
"""

from __future__ import annotations

from django.db.models import Q, QuerySet

from cms.paths import DEFAULT_LANGUAGE
from core.languages import lead, lead_version
from courses.public import PLAYABLE_VIDEO

from .models import AnswersIndexPage, QuestionPage


def answers_index() -> AnswersIndexPage | None:
    """The English Answers section (the section page itself; see `public_questions`)."""
    return AnswersIndexPage.objects.live().filter(locale__language_code=DEFAULT_LANGUAGE).first()


def question_candidates() -> QuerySet[QuestionPage]:
    """Every live Question version under a live Answers section of its own language, with a
    playable video. Scheduled publishing and workflows bypass the form's video check; this
    rule doesn't."""
    sections = list(AnswersIndexPage.objects.live())
    if not sections:
        return QuestionPage.objects.none()
    under = Q()
    for section in sections:
        under |= Q(path__startswith=section.path, depth=section.depth + 1)
    return QuestionPage.objects.live().filter(under).filter(PLAYABLE_VIDEO)


def public_questions() -> QuerySet[QuestionPage]:
    """One row per public Question: English when public, else the version that exists."""
    return lead(question_candidates())


def public_question(slug: str) -> QuestionPage | None:
    """The public Question at `/answers/{slug}` (English first when two share a slug)."""
    found = list(public_questions().filter(slug=slug).select_related("subject", "video", "locale"))
    found.sort(key=lambda question: question.locale.language_code != DEFAULT_LANGUAGE)
    return found[0] if found else None


def public_lead(page: QuestionPage) -> QuestionPage | None:
    """The public row standing for `page`'s Question (any of its versions), or None."""
    return public_questions().filter(translation_key=page.translation_key).first()


def is_public(page: QuestionPage) -> bool:
    return public_questions().filter(translation_key=page.translation_key).exists()


def question_path(page: QuestionPage) -> str:
    """Locale-free path; the lead version's slug names the Question in every language."""
    if getattr(page, "shown_language", None) is not None:  # already a `public_questions()` row
        return f"/answers/{page.slug}"
    return f"/answers/{lead_version(page).slug}"
