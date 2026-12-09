"""The member's profile answers in their data export (slice 019 FR-020, data-model.md § export).

Every answer the account holds, archived questions and answers hidden by `shown_if` included: it
is their data. Choices are written in English words, with the question's English wording.
"""

from __future__ import annotations

from typing import Any

from . import selectors
from .models import ProfileAnswer


def export_section(user: Any) -> list[dict[str, Any]]:
    rows = (
        ProfileAnswer.objects.filter(user=user)
        .select_related("question")
        .order_by("question__sort_order", "question__pk")
    )
    found = []
    for row in rows:
        question = row.question
        found.append(
            {
                "question": question.label("en"),
                "question_key": question.key,
                "archived": question.archived,
                "answer": selectors.words(
                    question, row.value(), selectors.english_labels(question)
                ),
            }
        )
    return found
