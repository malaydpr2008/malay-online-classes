"""Document downloads, only for documents used by public content (research R13, SC-008)."""

from __future__ import annotations

import os
from typing import Any

from django.contrib.contenttypes.models import ContentType
from django.http import FileResponse, Http404, HttpRequest
from wagtail.documents.models import Document
from wagtail.models import Page, ReferenceIndex

from cms.paths import source_page

from .models import CoursePage, LearningPath, LessonPage, Subject, course_of
from .public import public_chapters, public_courses


def _page_is_public(page: Page) -> bool:
    page = page.specific
    if not page.live:
        return False
    source = source_page(page)
    if source is None or not source.live:
        return False
    source = source.specific
    if isinstance(source, CoursePage):
        return public_courses().filter(pk=source.pk).exists()
    if isinstance(source, LessonPage):
        course = course_of(source)
        if course is None or not public_courses().filter(pk=course.pk).exists():
            return False
        chapter_path = source.path[: -Page.steplen]
        return any(chapter.path == chapter_path for chapter in public_chapters(course))
    return True  # CMS pages (Home, Standard, Legal) are public when live


def _object_is_public(model: Any, object_id: Any) -> bool:
    if model is None:
        return False
    if issubclass(model, Page):
        page = Page.objects.filter(pk=object_id).first()
        return page is not None and _page_is_public(page)
    if issubclass(model, LearningPath):
        return LearningPath.objects.filter(pk=object_id, live=True).exists()
    if issubclass(model, Subject):
        return Subject.objects.filter(pk=object_id, is_archived=False).exists()
    return False


def is_public(document: Document) -> bool:
    references = ReferenceIndex.get_references_to(document)
    seen: set[tuple[int, Any]] = set()
    for content_type_id, object_id in references.values_list("base_content_type_id", "object_id"):
        if (content_type_id, object_id) in seen:
            continue
        seen.add((content_type_id, object_id))
        model = ContentType.objects.get_for_id(content_type_id).model_class()
        if _object_is_public(model, object_id):
            return True
    return False


def download(request: HttpRequest, document_id: int, filename: str) -> FileResponse:
    document = Document.objects.filter(pk=document_id).first()
    if (
        document is None
        or os.path.basename(document.file.name) != filename
        or not is_public(document)
    ):
        raise Http404("Not found")
    try:
        handle = document.file.open("rb")
    except OSError as exc:
        raise Http404("Not found") from exc
    response = FileResponse(handle, as_attachment=True, filename=filename)
    response["Cache-Control"] = "public, max-age=3600"
    response["X-Content-Type-Options"] = "nosniff"
    return response
