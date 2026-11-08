"""Builders for Q&A tests: the answers section, Questions and suggestions."""

from __future__ import annotations

from typing import Any

from django.contrib.auth import get_user_model

from cms.site_setup import ensure_translation
from courses.tests.factories import ready_video, site, subject, tag
from qa.models import QuestionPage, QuestionSuggestion, QuestionTag
from qa.site_setup import ensure_answers_index


def answers_site() -> dict[str, Any]:
    pages = site()
    pages["answers"] = ensure_answers_index()
    return pages


def question(
    title: str = "What is a fraction, really?",
    slug: str = "what-is-a-fraction",
    *,
    publish: bool = True,
    tags: tuple[str, ...] = ("board-exam",),
    video: Any = "ready",
    **fields: Any,
) -> QuestionPage:
    """A Question under the answers section, published with a ready video by default."""
    index = ensure_answers_index()
    values: dict[str, Any] = {"question": f"{title} Please explain with an example.", **fields}
    values.setdefault("subject", subject())
    if video == "ready":
        video = ready_video(title=f"Answer: {title}")
    page = QuestionPage(title=title, slug=slug, video=video, live=False, **values)
    page.question_tags = [
        QuestionTag(tag=tag(name=s.replace("-", " ").title(), slug=s)) for s in tags
    ]
    index.add_child(instance=page)
    revision = page.save_revision()
    if publish:
        revision.publish()
    page.refresh_from_db()
    return page


def translate_question(page: QuestionPage, title: str = "भिन्न असल में क्या है?") -> QuestionPage:
    hi = ensure_translation(page, "hi", title=title, question="भिन्न को उदाहरण से समझाइए।")
    hi.refresh_from_db()
    return hi


def learner(email: str = "learner@example.com", name: str = "Priya Sharma", **extra: Any) -> Any:
    users = get_user_model().objects
    found = users.filter(email=email).first()
    return found or users.create_user(email=email, password="x-Pass-12345", full_name=name, **extra)


def suggestion(user: Any = None, title: str = "How do I add two fractions?", **fields: Any) -> Any:
    return QuestionSuggestion.objects.create(user=user or learner(), title=title, **fields)
