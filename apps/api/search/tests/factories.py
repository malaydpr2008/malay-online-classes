"""Builders for search tests: a small public library, indexed and embedded (fake embedder)."""

from __future__ import annotations

from typing import Any

from courses.models import ChapterPage, LessonPage
from courses.tests.factories import course, rich_text, subject
from qa.tests.factories import answers_site, question
from search import indexing


def lesson(
    chapter: ChapterPage, title: str, slug: str, text: str = "", **fields: Any
) -> LessonPage:
    page = LessonPage(title=title, slug=slug, body=[rich_text(f"<p>{text}</p>")], **fields)
    chapter.add_child(instance=page)
    page.save_revision().publish()
    page.refresh_from_db()
    return page


def library() -> dict[str, Any]:
    """Two courses with named lessons, two Questions, everything indexed and embedded."""
    answers_site()
    maths = subject()
    algebra = course(
        "Algebra basics",
        "algebra-basics",
        chapters=1,
        lessons=0,
        resource_lesson=False,
        subject=maths,
        short_description="Variables, expressions and linear equations",
    )
    chapter = ChapterPage.objects.child_of(algebra).first()
    quadratic = lesson(
        chapter,
        "Solving quadratic equations",
        "quadratic-equations",
        "Factorise, complete the square or use the formula to solve quadratic equations.",
    )
    linear = lesson(chapter, "Linear equations", "linear-equations", "One variable, step by step.")
    programming = subject(name="Programming", slug="programming")
    python = course(
        "Python for beginners",
        "python-for-beginners",
        chapters=1,
        lessons=0,
        resource_lesson=False,
        subject=programming,
        short_description="Write your first programs",
    )
    py_chapter = ChapterPage.objects.child_of(python).first()
    loops = lesson(py_chapter, "Loops in Python", "loops", "For loops and while loops repeat code.")
    fraction = question()
    velocity = question(
        "What is the difference between speed and velocity?",
        "speed-and-velocity",
        tags=("physics",),
    )
    algebra.refresh_from_db()
    python.refresh_from_db()
    indexing.rebuild()
    indexing.embed_pending()
    return {
        "algebra": algebra,
        "python": python,
        "quadratic": quadratic,
        "linear": linear,
        "loops": loops,
        "fraction": fraction,
        "velocity": velocity,
    }
