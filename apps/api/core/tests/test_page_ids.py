"""Slice 018b (research R3): every payload the website renders as one admin page carries `page_id`,
the id of the version actually shown (the English page when a Hindi request falls back)."""

import pytest
from django.core.cache import cache
from django.test import Client

from blog.tests.factories import article, blog_index, blog_site
from cms.tests.factories import build_site
from courses.models import LessonPage
from courses.public import public_lessons
from courses.tests.factories import course, translate_course
from qa.models import AnswersIndexPage
from qa.tests.factories import answers_site, question

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()
    yield
    cache.clear()


def get(url: str, locale: str = "en", **params: str) -> dict:
    response = Client().get(url, {"locale": locale, **params})
    assert response.status_code == 200, (url, response.content[:300])
    return response.json()


def test_a_cms_page_carries_its_id():
    pages = build_site()
    data = get("/api/v1/cms/pages/resolve/", path="/about")
    assert data["page_id"] == pages["about"].pk == data["id"]


def test_course_and_lesson_carry_the_version_shown():
    answers_site()
    english = course()
    hindi = translate_course(english)
    lesson = public_lessons(english)[0]

    assert get("/api/v1/courses/algebra-basics/")["page_id"] == english.pk
    assert get("/api/v1/courses/algebra-basics/", "hi")["page_id"] == hindi.pk
    path = f"/api/v1/courses/algebra-basics/lessons/{lesson.slug}/"
    assert get(path)["page_id"] == lesson.pk
    hindi_lesson = LessonPage.objects.get(
        translation_key=lesson.translation_key, locale__language_code="hi"
    )
    assert get(path, "hi")["page_id"] == hindi_lesson.pk


def test_the_catalog_and_answers_list_carry_their_section_page():
    pages = answers_site()
    course()
    assert get("/api/v1/courses/")["page_id"] == pages["index"].pk
    answers = AnswersIndexPage.objects.get(locale__language_code="en")
    assert get("/api/v1/questions/")["page_id"] == answers.pk
    assert get("/api/v1/questions/", "hi")["page_id"] in {
        answers.pk,
        *AnswersIndexPage.objects.filter(locale__language_code="hi").values_list("pk", flat=True),
    }


def test_a_question_carries_its_id():
    answers_site()
    page = question()
    assert get(f"/api/v1/questions/{page.slug}/")["page_id"] == page.pk


def test_the_blog_and_an_article_carry_their_ids():
    blog_site()
    page = article()
    assert get("/api/v1/blog/")["page_id"] == blog_index("en").pk
    assert get(f"/api/v1/blog/articles/{page.slug}/")["page_id"] == page.pk
