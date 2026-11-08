"""Block 8 Q&A highlights (slice 007, research R12)."""

import pytest
from django.utils import translation

from cms.blocks import LessonBodyBlock, PageBodyBlock
from cms.blocks.qa_highlights import QaHighlightsBlock
from qa.tests.factories import answers_site, question, translate_question

from .factories import OPTIONS
from .test_blocks import check_against_schema

pytestmark = pytest.mark.django_db


def api(block, raw):
    return block.get_api_representation(block.to_python(raw))


def highlights(**extra):
    return {"heading": "Your questions, answered", "source": "latest", "questions": [],
            "limit": 4, "see_all": True, "options": OPTIONS, **extra}  # fmt: skip


@pytest.fixture
def three():
    answers_site()
    return [question(f"Question number {n} about maths", f"question-{n}") for n in range(3)]


def test_latest_shows_the_newest_public_questions(three):
    block = QaHighlightsBlock()
    data = api(block, highlights(limit=3))
    check_against_schema(data, "QaHighlightsBlock")
    assert [card["slug"] for card in data["cards"]] == ["question-2", "question-1", "question-0"]
    assert data["see_all_href"] == "/answers" and data["questions"] == []
    three[2].unpublish()
    assert [card["slug"] for card in api(block, highlights())["cards"]] == [
        "question-1",
        "question-0",
    ]


def test_manual_keeps_the_chosen_order_and_skips_unpublished(three):
    block = QaHighlightsBlock()
    chosen = [three[0].pk, three[2].pk, three[1].pk]
    three[2].unpublish()
    data = api(block, highlights(source="manual", questions=chosen, see_all=False))
    assert data["questions"] == ["question-0", "question-1"]
    assert data["see_all_href"] is None


def test_cards_follow_the_page_language(three):
    translate_question(three[0], title="भिन्न असल में क्या है?")
    with translation.override("hi"):
        data = api(QaHighlightsBlock(), highlights())
    titles = [card["title"] for card in data["cards"]]
    assert "भिन्न असल में क्या है?" in titles


def test_no_questions_gives_no_cards():
    answers_site()
    assert api(QaHighlightsBlock(), highlights())["cards"] == []


def test_highlights_are_for_pages_not_lessons():
    assert "qa_highlights" in PageBodyBlock.base_blocks
    assert "qa_highlights" not in LessonBodyBlock.base_blocks
