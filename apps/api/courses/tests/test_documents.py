"""Documents are downloadable only when used by public content (research R13, SC-008)."""

import os

import pytest
from django.test import Client

from courses.models import CourseResource, LessonPage, LessonResource

from .factories import course, make_document, site

pytestmark = pytest.mark.django_db


def download(document):
    name = os.path.basename(document.file.name)
    return Client().get(f"/api/v1/documents/{document.pk}/{name}")


def test_public_course_resource_downloads_as_attachment():
    site()
    page = course()
    document = make_document()
    CourseResource.objects.create(page=page, document=document)
    page.save()  # reference index follows the saved page
    response = download(document)
    assert response.status_code == 200
    assert response["Content-Disposition"].startswith("attachment")
    assert response["X-Content-Type-Options"] == "nosniff"
    assert b"".join(response.streaming_content).startswith(b"%PDF")


def test_document_of_draft_or_unused_content_is_404():
    site()
    draft = course("Draft", "draft", publish=False)
    document = make_document()
    CourseResource.objects.create(page=draft, document=document)
    draft.save()
    assert download(document).status_code == 404
    assert download(make_document("Unused", "unused.pdf")).status_code == 404


def test_document_of_unpublished_lesson_is_404():
    site()
    page = course(chapters=1, lessons=1)
    lesson = LessonPage.objects.descendant_of(page).get(slug="worksheet")
    document = make_document()
    LessonResource.objects.create(page=lesson, document=document)
    lesson.save()
    assert download(document).status_code == 200
    lesson.unpublish()
    assert download(document).status_code == 404


def test_wrong_filename_is_404():
    site()
    page = course()
    document = make_document()
    CourseResource.objects.create(page=page, document=document)
    page.save()
    assert Client().get(f"/api/v1/documents/{document.pk}/other.pdf").status_code == 404
