"""Denormalised course facts, recomputed on every structural change (research R4, FR-009)."""

from __future__ import annotations

from wagtail.models import Page

from cms.paths import source_page

from .models import CoursePage
from .public import localized_pages, public_lessons


def recompute(course: Page | None) -> None:
    """Update lesson count, total minutes and last-updated of every language version.

    Uses `update()`: no new revision, no publish signal (no loops).
    """
    if course is None:
        return
    source = source_page(course)
    if source is None:
        return
    lessons = public_lessons(source)
    stamps = [source.last_published_at, *(lesson.last_published_at for lesson in lessons)]
    published = [stamp for stamp in stamps if stamp]
    updated_at = max(published) if published else None
    versions = CoursePage.objects.filter(translation_key=source.translation_key).select_related(
        "locale"
    )
    for version in versions:
        language = version.locale.language_code
        served = localized_pages(lessons, language)
        minutes = sum(served[lesson.translation_key][0].duration_minutes for lesson in lessons)
        CoursePage.objects.filter(pk=version.pk).update(
            lesson_count=len(lessons), total_minutes=minutes, content_updated_at=updated_at
        )
