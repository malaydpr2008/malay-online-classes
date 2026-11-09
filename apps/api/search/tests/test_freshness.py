"""US6 (FR-023, FR-024, SC-006): publishing alone keeps search current, with no manual rebuild."""

import pytest

from courses.models import ChapterPage
from courses.tests.factories import course, site, translate_course
from qa.site_setup import ensure_answers_index
from qa.tests.factories import question
from search import engine
from search.models import SearchDocument, SearchEmbedding
from search.tests.factories import lesson

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _site(db):
    site()
    ensure_answers_index()


def found(text, kind):
    return engine.search(text, kinds=[kind]).keys(kind)


def test_publish_edit_unpublish_a_lesson():
    page = course("Physics", "physics", chapters=1, lessons=0, resource_lesson=False)
    chapter = ChapterPage.objects.child_of(page).first()
    new = lesson(
        chapter, "Newton's laws of motion", "newtons-laws", "Force equals mass times acceleration."
    )
    key = new.translation_key
    assert key in found("newton", "lesson")  # word data at once
    assert SearchEmbedding.objects.filter(key=key).exists()  # meaning data (worker; eager here)

    new.title = "Laws of motion"
    new.save_revision().publish()
    assert key in found("motion", "lesson")

    new.unpublish()
    assert key not in found("motion", "lesson")
    assert not SearchDocument.objects.filter(key=key).exists()


def test_chapter_unpublish_hides_its_lessons_and_course_rename_reaches_them():
    page = course("Chemistry", "chemistry", chapters=1, lessons=0, resource_lesson=False)
    chapter = ChapterPage.objects.child_of(page).first()
    acids = lesson(chapter, "Acids and bases", "acids", "pH below seven.")
    page.title = "Chemistry essentials"
    page.save_revision().publish()
    assert acids.translation_key in found("essentials", "lesson")  # course title is in its lessons
    chapter.unpublish()
    assert acids.translation_key not in found("acids", "lesson")


def test_hindi_translation_is_found_in_hindi():
    page = course(chapters=1, lessons=1, resource_lesson=False)
    translate_course(page)
    assert page.translation_key in found("बीजगणित", "course")


def test_question_delete_and_subject_rename():
    asked = question("Why is the sky blue?", "sky-blue")
    assert asked.translation_key in found("sky", "question")
    subject = asked.subject
    subject.name = "Astronomy"
    subject.save()  # the snippet signal re-indexes its Questions
    assert asked.translation_key in found("astronomy", "question")
    asked.delete()
    assert asked.translation_key not in found("sky", "question")
