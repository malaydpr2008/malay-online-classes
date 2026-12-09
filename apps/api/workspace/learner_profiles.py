"""Profile filters, columns and the CSV of Reports → Learners (slice 019 US3).

Contract: specs/019-member-profiles/contracts/workspace.md.

Reads go through `profiles.selectors`: hidden answers (their `shown_if` not met) count as
missing and are never shown; archived questions are not offered as filters but keep their CSV
column and their place on the Learner page.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

from django.db.models import QuerySet
from django.http import QueryDict

from profiles import selectors
from profiles.models import ProfileQuestion

from .periods import KOLKATA

PHONE = {"given": "Phone given", "missing": "No phone"}
CSV_CHUNK = 1_000


@dataclass
class Filters:
    phone: str = ""
    answers: dict[str, str] = field(default_factory=dict)
    texts: dict[str, str] = field(default_factory=dict)

    @property
    def active(self) -> bool:
        return bool(self.phone or self.answers or self.texts)


def parse(params: QueryDict) -> Filters:
    """`phone`, `a_<key>` and `t_<key>` from the query string; anything else is ignored."""
    found = Filters(phone=params.get("phone", "") if params.get("phone") in PHONE else "")
    for name in params:
        value = str(params.get(name, "")).strip()[:100]
        if not value:
            continue
        if name.startswith("a_"):
            found.answers[name[2:]] = value
        elif name.startswith("t_"):
            found.texts[name[2:]] = value
    return found


def controls(filters: Filters) -> list[dict[str, Any]]:
    """One control per active question for the filter form, in the questions' order."""
    found = []
    for question in selectors.questions():
        options = [("given", "Answered"), ("missing", "Not answered")]
        if question.has_choices:
            options += [(c.key, c.label) for c in selectors.choices_for(question, "en")]
        found.append(
            {
                "key": question.key,
                "label": question.label("en"),
                "text": not question.has_choices,
                "options": options,
                "chosen": filters.answers.get(question.key, ""),
                "typed": filters.texts.get(question.key, ""),
            }
        )
    return found


@dataclass(frozen=True)
class ProfileLine:
    question: str
    answer: str
    archived: bool


def profile_of(user: Any) -> list[ProfileLine]:
    """The Learner page's Profile list: visible answers, archived questions marked."""
    answers = selectors.visible_answers(user)
    return [
        ProfileLine(question.label("en"), words, question.archived)
        for question in selectors.questions(include_archived=True)
        if question.key in answers
        and (words := selectors.words(question, answers[question.key], _labels(question)))
    ]


def _labels(question: ProfileQuestion) -> dict[str, str]:
    return selectors.english_labels(question) if question.has_choices else {}


def csv_rows(users: QuerySet[Any]) -> Iterator[list[str]]:
    """Header, then one row per account (archived questions included), read in chunks so a
    long list streams without holding every account in memory."""
    every = selectors.questions(include_archived=True)
    labels = {question.key: _labels(question) for question in every}
    yield [
        "Name",
        "Email",
        "Phone",
        "Joined",
        "Last sign-in",
        "Roles",
        *(question.label("en") for question in every),
    ]
    ids = list(users.values_list("pk", flat=True))
    model = users.model
    for start in range(0, len(ids), CSV_CHUNK):
        chunk = ids[start : start + CSV_CHUNK]
        accounts = {u.pk: u for u in model.objects.filter(pk__in=chunk).prefetch_related("groups")}
        answers = selectors.answers_for(chunk)
        for pk in chunk:
            user = accounts.get(pk)
            if user is None:
                continue
            given = answers.get(pk, {})
            yield [
                user.full_name,
                user.email,
                user.phone,
                _day(user.date_joined),
                _day(user.last_login),
                "; ".join(sorted(group.name for group in user.groups.all())),
                *(
                    selectors.words(q, given[q.key], labels[q.key]) if q.key in given else ""
                    for q in every
                ),
            ]


def _day(value: Any) -> str:
    return value.astimezone(KOLKATA).strftime("%Y-%m-%d") if value else ""
