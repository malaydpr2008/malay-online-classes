"""Saving a member's profile answers (slice 019 data-model.md § validation).

Every question is optional.
"""

from __future__ import annotations

from typing import Any

from django.db import transaction

from . import selectors
from .models import ProfileAnswer, ProfileQuestion

UNKNOWN = "There is no such question."
NOT_A_CHOICE = "Pick from the choices offered."
ONE_CHOICE = "Pick one choice."
TOO_LONG = "Keep it to {limit} characters."
NOT_TEXT = "Write a short answer."


def _empty(value: Any) -> bool:
    return (
        value is None
        or value == ""
        or value == []
        or (isinstance(value, str) and not value.strip())
    )


def _clean(question: ProfileQuestion, value: Any) -> tuple[str, list[str]]:
    """(text, choices) for a non-empty answer, or ValueError with the member-facing message."""
    if question.kind == ProfileQuestion.Kind.TEXT:
        if not isinstance(value, str):
            raise ValueError(NOT_TEXT)
        text = " ".join(value.split())
        if len(text) > question.max_length:
            raise ValueError(TOO_LONG.format(limit=question.max_length))
        return text, []
    keys = [value] if isinstance(value, str) else value
    if not isinstance(keys, list) or not all(isinstance(key, str) for key in keys):
        raise ValueError(NOT_A_CHOICE)
    keys = list(dict.fromkeys(keys))  # once each, in the order given
    if question.kind == ProfileQuestion.Kind.CHOICE and len(keys) != 1:
        raise ValueError(ONE_CHOICE)
    offered = {choice.key for choice in selectors.choices_for(question, "en")}
    if any(key not in offered for key in keys):
        raise ValueError(NOT_A_CHOICE)
    return "", keys


def save_answers(user: Any, data: dict[str, Any]) -> dict[str, list[str]]:
    """Store the answers sent (only those keys change); an empty value clears the answer.
    Returns errors by question key, and saves nothing when there is any."""
    by_key = {question.key: question for question in selectors.questions()}
    cleaned: dict[ProfileQuestion, tuple[str, list[str]] | None] = {}
    errors: dict[str, list[str]] = {}
    for key, value in data.items():
        question = by_key.get(key)
        if question is None:
            errors[key] = [UNKNOWN]
            continue
        if _empty(value):
            cleaned[question] = None
            continue
        try:
            cleaned[question] = _clean(question, value)
        except ValueError as exc:
            errors[key] = [str(exc)]
    if errors:
        return errors
    with transaction.atomic():
        for question, answer in cleaned.items():
            if answer is None:
                ProfileAnswer.objects.filter(user=user, question=question).delete()
                continue
            text, choices = answer
            ProfileAnswer.objects.update_or_create(
                user=user, question=question, defaults={"text": text, "choices": choices}
            )
    return {}
