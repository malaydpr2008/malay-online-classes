"""Reading profile questions and answers (slice 019 research R6, R7, R10).

Every read of answers goes through here: the member's own `/me` section, the export, the
workspace's Learners report and its CSV. Hidden answers (a `shown_if` condition no longer met) are
kept but never shown or filtered on (FR-011).
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from django.db.models import Exists, OuterRef, Prefetch, QuerySet

from .models import ProfileAnswer, ProfileChoice, ProfileQuestion


@dataclass(frozen=True)
class Choice:
    key: str
    label: str


def questions(*, include_archived: bool = False) -> list[ProfileQuestion]:
    """Questions in order with their choices (one query each); archived ones only when asked for."""
    choices = ProfileChoice.objects.order_by("sort_order", "pk")
    rows = ProfileQuestion.objects.select_related("shown_if__question").prefetch_related(
        Prefetch("choices", queryset=choices)
    )
    if not include_archived:
        rows = rows.filter(archived=False)
    return list(rows)


def subject_choices(language: str) -> list[Choice]:
    """The site's Subjects as choices: one per `translation_key`, in the reader's language where
    it exists (else English, else the version there is). Archived Subjects are not offered."""
    from courses.models import Subject

    by_key: dict[str, dict[str, Any]] = defaultdict(dict)
    order: dict[str, tuple[int, str]] = {}
    rows = (
        Subject.objects.filter(is_archived=False)
        .select_related("locale")
        .order_by("sort_order", "name")
    )
    for subject in rows:
        key = str(subject.translation_key)
        by_key[key][subject.locale.language_code] = subject
        order.setdefault(key, (subject.sort_order, subject.name))
    found = []
    for key in sorted(by_key, key=lambda k: order[k]):
        versions = by_key[key]
        shown = versions.get(language) or versions.get("en") or next(iter(versions.values()))
        found.append(Choice(key, shown.name))
    return found


def choices_for(
    question: ProfileQuestion, language: str, *, include_archived: bool = False
) -> list[Choice]:
    if question.kind == ProfileQuestion.Kind.SUBJECTS:
        return subject_choices(language)
    return [
        Choice(choice.key, choice.label(language))
        for choice in question.choices.all()
        if include_archived or not choice.archived
    ]


def answers_of(user: Any) -> dict[str, Any]:
    """The member's answers by question key: text, or a list of choice keys."""
    rows = ProfileAnswer.objects.filter(user=user).select_related("question")
    return {row.question.key: row.value() for row in rows}


def is_visible(question: ProfileQuestion, answers: dict[str, Any]) -> bool:
    """A question with `shown_if` shows only while the member's answer holds that choice."""
    condition = question.shown_if
    if condition is None:
        return True
    given = answers.get(condition.question.key)
    return isinstance(given, list) and condition.key in given


def visible_answers(user: Any) -> dict[str, Any]:
    """Answers to questions the member can see now (hidden ones are kept but left out, FR-011)."""
    answers = answers_of(user)
    by_key = {question.key: question for question in questions(include_archived=True)}
    return {
        key: value
        for key, value in answers.items()
        if key in by_key and is_visible(by_key[key], answers)
    }


# ── the workspace (Reports → Learners, research R10) ──────────────────────────────────────


def _visible_answer(question: ProfileQuestion) -> QuerySet[ProfileAnswer]:
    """Answers to `question` for the outer user, only while its `shown_if` condition holds."""
    answers = ProfileAnswer.objects.filter(user=OuterRef("pk"), question=question)
    condition = question.shown_if
    if condition is not None:
        answers = answers.filter(
            Exists(
                ProfileAnswer.objects.filter(
                    user=OuterRef("user"),
                    question_id=condition.question_id,
                    choices__contains=[condition.key],
                )
            )
        )
    return answers


def matching(users: QuerySet[Any], filters: dict[str, str], texts: dict[str, str]) -> QuerySet[Any]:
    """`users` narrowed by profile filters: `filters[key]` is a choice key, `given` or
    `missing`; `texts[key]` is text the answer must contain (case-insensitive). Unknown or archived
    questions are ignored."""
    by_key = {question.key: question for question in questions()}
    for key, wanted in filters.items():
        question = by_key.get(key)
        if question is None or not wanted:
            continue
        answers = _visible_answer(question)
        if wanted == "given":
            users = users.filter(Exists(answers))
        elif wanted == "missing":
            users = users.filter(~Exists(answers))
        elif question.has_choices:
            users = users.filter(Exists(answers.filter(choices__contains=[wanted])))
    for key, text in texts.items():
        question = by_key.get(key)
        if question is None or question.has_choices or not text.strip():
            continue
        users = users.filter(Exists(_visible_answer(question).filter(text__icontains=text.strip())))
    return users


def any_of(users: QuerySet[Any], wanted: dict[str, list[str]]) -> QuerySet[Any]:
    """`users` who gave one of the wanted answers to every question named (slice 022). Unlike
    `matching`, an archived question still counts and an unknown one matches nobody: this decides
    who gets a message, so it must never reach more people than asked for."""
    if not wanted:
        return users
    by_key = {question.key: question for question in questions(include_archived=True)}
    for key, choices in wanted.items():
        question = by_key.get(key)
        if question is None or not choices:
            return users.none()
        users = users.filter(Exists(_visible_answer(question).filter(choices__overlap=choices)))
    return users


def answers_for(user_ids: list[int]) -> dict[int, dict[str, Any]]:
    """User id → {question key: value} for a page of users, in one query (hidden answers
    left out)."""
    found: dict[int, dict[str, Any]] = defaultdict(dict)
    rows = ProfileAnswer.objects.filter(user_id__in=user_ids).select_related("question")
    for row in rows:
        found[row.user_id][row.question.key] = row.value()
    by_key = {question.key: question for question in questions(include_archived=True)}
    return {
        user_id: {
            key: value
            for key, value in answers.items()
            if key in by_key and is_visible(by_key[key], answers)
        }
        for user_id, answers in found.items()
    }


def words(question: ProfileQuestion, value: Any, labels: dict[str, str]) -> str:
    """An answer as English words for staff (Learner page, CSV): text as typed, choices
    `; `-joined."""
    if question.kind == ProfileQuestion.Kind.TEXT:
        return str(value or "")
    return "; ".join(labels.get(key, key) for key in value or [])


def english_labels(question: ProfileQuestion) -> dict[str, str]:
    """Choice key → English words, archived choices included (old answers still read)."""
    return {
        choice.key: choice.label for choice in choices_for(question, "en", include_archived=True)
    }
