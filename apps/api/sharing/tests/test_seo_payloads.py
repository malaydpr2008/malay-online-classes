"""Every public payload's `seo.image` is the card, except an uploaded CMS social image (008 R3)."""

from __future__ import annotations

import pytest
from django.test import Client

from cms.models import StandardPage
from courses.public import public_lessons
from courses.tests.factories import course, make_image, translate_course
from courses.tests.test_paths_api import make_path
from qa.tests.factories import answers_site, question
from sharing import cards

pytestmark = pytest.mark.django_db


@pytest.fixture
def pages():
    return answers_site()


def get(url, **params):
    response = Client().get(url, params)
    assert response.status_code == 200, response.content
    return response.json()


def assert_card(image, card):
    expected = {"src": card.url, "width": 1200, "height": 630, "alt": card.title, "sources": []}
    assert image == expected


def test_course_payload_uses_the_card_in_each_language(pages):
    algebra = course()
    translate_course(algebra)
    for locale in ("en", "hi"):
        data = get("/api/v1/courses/algebra-basics/", locale=locale)
        assert_card(data["seo"]["image"], cards.course_card(algebra, locale))
    assert get("/api/v1/courses/algebra-basics/", locale="hi")["seo"]["image"]["alt"] == (
        "बीजगणित की बुनियाद"
    )


def test_lesson_payload_has_card_and_published_at(pages):
    algebra = course()
    lesson = public_lessons(algebra)[0]
    data = get(f"/api/v1/courses/algebra-basics/lessons/{lesson.slug}/", locale="en")
    assert_card(data["seo"]["image"], cards.lesson_card(lesson, "en", algebra))
    assert data["lesson"]["published_at"].startswith(str(lesson.first_published_at.year))


def test_subject_and_path_payloads(pages):
    algebra = course()
    subject = algebra.subject
    assert_card(
        get(f"/api/v1/subjects/{subject.slug}/")["seo"]["image"], cards.subject_card(subject, "en")
    )
    path = make_path([algebra])
    assert_card(
        get(f"/api/v1/learning-paths/{path.slug}/")["seo"]["image"], cards.path_card(path, "en")
    )


def test_question_payload(pages):
    q = question()
    data = get(f"/api/v1/questions/{q.slug}/", locale="en")
    assert_card(data["seo"]["image"], cards.question_card(q, "en"))


def test_cms_page_uses_its_social_image_else_a_card(pages):
    about = StandardPage.objects.get(slug="about", locale__language_code="en")
    data = get("/api/v1/cms/pages/resolve/", path="/about", locale="en")
    assert_card(data["seo"]["image"], cards.page_card(about, "en"))
    about.social_image = make_image()
    about.save_revision().publish()
    image = get("/api/v1/cms/pages/resolve/", path="/about", locale="en")["seo"]["image"]
    assert image["src"].startswith("/media/") or "/images/" in image["src"]
    assert (image["width"], image["height"]) == (1200, 630)


def test_home_uses_the_site_home_card(pages):
    data = get("/api/v1/cms/pages/resolve/", path="/", locale="hi")
    assert_card(data["seo"]["image"], cards.site_card("home", "hi"))


def test_site_chrome_lists_the_listing_cards(pages):
    data = get("/api/v1/cms/site/", locale="hi")
    assert set(data["cards"]) == {"home", "courses", "paths", "answers"}
    assert_card(data["cards"]["answers"], cards.site_card("answers", "hi"))


def test_republishing_a_new_title_changes_the_image_url(pages):
    """FR-004 / SC-008: WhatsApp and Facebook cache by URL, so a new title needs a new URL."""
    algebra = course()
    old = get("/api/v1/courses/algebra-basics/")["seo"]["image"]["src"]
    algebra.title = "Algebra, step by step"
    algebra.save_revision().publish()
    new = get("/api/v1/courses/algebra-basics/")["seo"]["image"]["src"]
    assert new != old
    response = Client().get(old)
    assert (response.status_code, response["Location"]) == (301, new)
