import pytest

from courses.models import ChapterPage
from courses.tests.factories import course, site, translate_course
from qa.site_setup import ensure_answers_index
from qa.tests.factories import question, translate_question
from search.documents import public_keys, tokens, versions, words

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _site(db):
    site()


def test_tokens_keep_devanagari_words_whole():
    assert tokens("त्रिकोणमिति के नियम, Python's loops!") == [
        "त्रिकोणमिति",
        "के",
        "नियम",
        "python",
        "s",
        "loops",
    ]
    assert words("a C++ class 10 त्रिकोणमिति") == ["class", "त्रिकोणमिति"]


def test_course_parts_and_hindi_version():
    page = course(chapters=1, lessons=1, resource_lesson=False)
    translate_course(page)
    found = {v.locale: v for v in versions("course", page.translation_key)}
    assert set(found) == {"en", "hi"}
    en = found["en"]
    assert en.a == "Algebra basics"
    assert "for everyone" in en.b
    assert "Mathematics" in en.c and "Board exam" in en.c and "Asha Verma" in en.c
    assert found["hi"].a == "बीजगणित की बुनियाद"
    assert len(en.embed_hash) == 64
    assert en.passage.startswith("Algebra basics")


def test_lesson_parts_carry_course_and_transcript_slot():
    page = course(chapters=1, lessons=1, resource_lesson=False)
    lesson = ChapterPage.objects.child_of(page).first().get_children().specific().first()
    (version,) = versions("lesson", lesson.translation_key)
    assert version.a == lesson.title
    assert version.b == "Algebra basics"
    assert version.course_key == page.translation_key
    assert version.c  # body text


def test_question_parts():
    ensure_answers_index()
    page = question()
    translate_question(page)
    found = {v.locale: v for v in versions("question", page.translation_key)}
    assert "Please explain" in found["en"].b
    assert found["hi"].a == "भिन्न असल में क्या है?"


def test_non_public_items_have_no_versions():
    page = course(chapters=1, lessons=1, resource_lesson=False, publish=False)
    assert versions("course", page.translation_key) == []
    assert page.translation_key not in public_keys("course")
