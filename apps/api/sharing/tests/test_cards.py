"""Card inputs, versions and resolution (slice 008, research R2/R3, FR-002 to FR-004)."""

from __future__ import annotations

import pytest

from courses.tests.factories import course, make_image, ready_video, translate_course, video_lesson
from qa.tests.factories import answers_site, question
from sharing import cards
from sharing.cards import Card

pytestmark = pytest.mark.django_db


@pytest.fixture
def pages():
    return answers_site()


def first_lesson(page):
    from courses.public import public_lessons

    return public_lessons(page)[0]


def test_course_card_shows_title_badge_colour_and_cover(pages):
    algebra = course()
    card = cards.course_card(algebra, "en")
    assert card.kind == "course"
    assert card.title == "Algebra basics"
    assert card.badge == "Course"
    assert card.colour == algebra.subject.colour
    assert card.picture == algebra.cover
    assert card.url == f"/og/course/{algebra.translation_key}/en-{card.version}.jpg"


def test_hindi_card_uses_the_hindi_title_and_badge(pages):
    algebra = course()
    translate_course(algebra)
    card = cards.course_card(algebra, "hi")
    assert card.title == "बीजगणित की बुनियाद"
    assert card.badge == "कोर्स"


def test_untranslated_hindi_card_falls_back_to_english_title(pages):
    card = cards.course_card(course(), "hi")
    assert card.title == "Algebra basics"
    assert card.badge == "कोर्स"


def test_masterclass_has_its_own_kind(pages):
    master = course(title="Thinking with shapes", slug="thinking", chapters=0, format="masterclass")
    card = cards.course_card(master, "en")
    assert (card.kind, card.badge) == ("masterclass", "Masterclass")


def test_version_changes_with_every_drawn_input():
    base = Card(kind="course", key="k", locale="en", title="A", badge="Course", colour="navy")
    variants = [
        Card(kind="course", key="k", locale="en", title="B", badge="Course", colour="navy"),
        Card(kind="course", key="k", locale="en", title="A", badge="Course", colour="rose"),
        Card(kind="course", key="k", locale="hi", title="A", badge="Course", colour="navy"),
    ]
    assert len({base.version, *(v.version for v in variants)}) == 4
    assert base.version == Card(**{**base.__dict__}).version  # deterministic


def test_version_changes_with_the_picture(pages):
    algebra = course()
    before = cards.course_card(algebra, "en").version
    algebra.cover = make_image()
    algebra.save_revision().publish()
    algebra.refresh_from_db()
    assert cards.course_card(algebra, "en").version != before


def test_article_lesson_uses_the_course_cover(pages):
    algebra = course()
    lesson = first_lesson(algebra)
    card = cards.lesson_card(lesson, "en")
    assert (card.kind, card.badge, card.title) == ("lesson", "Lesson", lesson.title)
    assert card.picture == algebra.cover
    assert card.colour == algebra.subject.colour


def test_video_lesson_uses_the_video_poster(pages):
    algebra = course()
    chapter = first_lesson(algebra).get_parent()
    poster = make_image()
    lesson = video_lesson(chapter, ready_video(poster=poster))
    assert cards.lesson_card(lesson, "en").picture == poster


def test_question_card(pages):
    q = question()
    card = cards.question_card(q, "en")
    assert (card.kind, card.badge, card.title) == ("question", "Answer", q.title)


def test_seo_image_shape(pages):
    card = cards.course_card(course(), "en")
    assert cards.seo_image(card) == {
        "src": card.url,
        "width": 1200,
        "height": 630,
        "alt": "Algebra basics",
        "sources": [],
    }


def test_resolve_public_content_only(pages):
    live = course()
    draft = course(title="Draft", slug="draft", publish=False)
    assert cards.resolve_card("course", str(live.translation_key), "en") is not None
    assert cards.resolve_card("course", str(draft.translation_key), "en") is None
    assert cards.resolve_card("masterclass", str(live.translation_key), "en") is None
    assert cards.resolve_card("course", "not-a-uuid", "en") is None
    assert cards.resolve_card("course", str(live.translation_key), "fr") is None
    assert cards.resolve_card("bogus", str(live.translation_key), "en") is None


def test_resolve_lesson_and_question(pages):
    lesson = first_lesson(course())
    q = question()
    lesson_card = cards.resolve_card("lesson", str(lesson.translation_key), "hi")
    question_card = cards.resolve_card("question", str(q.translation_key), "en")
    assert lesson_card is not None and lesson_card.title == lesson.title
    assert question_card is not None and question_card.title == q.title


def test_site_cards():
    home = cards.resolve_card("site", "home", "hi")
    assert home is not None and home.title.startswith("अंग्रेज़ी")
    assert cards.resolve_card("site", "nope", "en") is None
