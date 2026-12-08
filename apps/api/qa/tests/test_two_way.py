"""Questions in one language are public in both (slice 018d US2, FR-001 to FR-006, FR-009)."""

from __future__ import annotations

from typing import Any

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

from cms.blocks.qa_highlights import QaHighlightsBlock
from core.tests import language_fixtures as build
from engagement import targets
from engagement.models import Comment
from engagement.names import short_name
from qa.models import AnswersIndexPage, QuestionPage
from qa.public import is_public, public_questions
from sharing import events

pytestmark = pytest.mark.django_db

SLUG = "hindi-sample-question"


@pytest.fixture(autouse=True)
def _site() -> Any:
    cache.clear()
    build.ensure_site()
    yield
    cache.clear()


@pytest.fixture
def hindi() -> QuestionPage:
    return build.hindi_only_question()


def get(url: str, locale: str, **params: Any) -> Any:
    return APIClient().get(url, {"locale": locale, **params})


def rows(data: dict[str, Any], slug: str) -> list[dict[str, Any]]:
    return [row for row in data["results"] if row["slug"] == slug]


@pytest.mark.parametrize(("locale", "fallback"), [("en", True), ("hi", False)])
def test_list_shows_hindi_only_question_once(hindi: QuestionPage, locale: str, fallback) -> None:
    data = get("/api/v1/questions/", locale).json()
    found = rows(data, SLUG)
    assert len(found) == 1
    assert found[0]["content_locale"] == "hi" and found[0]["fallback"] is fallback
    assert found[0]["path"] == f"/answers/{SLUG}"
    assert data["count"] == 1
    subject = hindi.subject.slug
    filtered = get("/api/v1/questions/", locale, subject=subject).json()
    assert filtered["count"] == 1 and len(rows(filtered, SLUG)) == 1
    liked = get("/api/v1/questions/", locale, sort="liked").json()
    assert len(rows(liked, SLUG)) == 1


@pytest.mark.parametrize(("locale", "fallback"), [("en", True), ("hi", False)])
def test_detail_answers_in_both_languages(hindi: QuestionPage, locale: str, fallback) -> None:
    response = get(f"/api/v1/questions/{SLUG}/", locale)
    assert response.status_code == 200
    data = response.json()
    assert data["content_locale"] == "hi" and data["fallback"] is fallback
    assert data["title"] == hindi.title


@pytest.mark.parametrize("locale", ["en", "hi"])
def test_english_only_question_listed_for_hindi_readers(locale: str) -> None:
    build.english_only_question()
    found = rows(get("/api/v1/questions/", locale).json(), "english-only-question")
    assert len(found) == 1 and found[0]["content_locale"] == "en"
    assert found[0]["fallback"] is (locale == "hi")


def test_unplayable_video_hides_it_both_ways(hindi: QuestionPage) -> None:
    video = hindi.video
    assert video is not None
    video.stream_path = ""
    video.save()
    assert not is_public(hindi)
    for locale in ("en", "hi"):
        assert get(f"/api/v1/questions/{SLUG}/", locale).status_code == 404
        assert rows(get("/api/v1/questions/", locale).json(), SLUG) == []


def test_draft_hindi_section_hides_hindi_only_question_not_english(hindi) -> None:
    build.english_only_question()
    AnswersIndexPage.objects.get(locale__language_code="hi").unpublish()
    cache.clear()
    data = get("/api/v1/questions/", "hi").json()
    assert rows(data, SLUG) == []
    english = rows(data, "english-only-question")
    assert len(english) == 1 and english[0]["fallback"] is True
    assert get(f"/api/v1/questions/{SLUG}/", "en").status_code == 404


def test_unpublished_english_version_serves_the_hindi_one() -> None:
    from qa.tests.factories import question, translate_question

    english = question("How do I add fractions?", "add-fractions")
    hindi = translate_question(english)
    english.unpublish()
    cache.clear()
    data = get("/api/v1/questions/add-fractions/", "en").json()
    assert data["content_locale"] == "hi" and data["title"] == hindi.title


def test_highlights_block_includes_it(hindi: QuestionPage) -> None:
    block = QaHighlightsBlock()
    latest = block.get_api_representation(block.to_python({"source": "latest", "limit": 4}))
    assert [card["slug"] for card in latest["cards"]] == [SLUG]
    chosen = block.get_api_representation(
        block.to_python({"source": "manual", "questions": [hindi.pk], "limit": 4})
    )
    assert chosen["questions"] == [SLUG]


def test_similar_includes_it(hindi: QuestionPage, settings) -> None:
    from search import indexing

    settings.SEARCH = {**settings.SEARCH, "SIMILAR_MIN": 0.3}  # fake vectors: shared words only
    indexing.rebuild()
    indexing.embed_pending()
    response = APIClient().post(
        "/api/v1/questions/similar/", {"text": hindi.title, "locale": "en"}, format="json"
    )
    assert response.status_code == 200
    found = rows(response.json(), SLUG)
    assert len(found) == 1 and found[0]["content_locale"] == "hi"


def test_like_and_comment_are_accepted(hindi: QuestionPage) -> None:
    user = get_user_model().objects.create_user(
        email="asha@example.com", password="x-Pass-12345", full_name="Asha Verma Singh"
    )
    client = APIClient()
    client.force_authenticate(user)
    base = f"/api/v1/engagement/question/{hindi.translation_key}/"
    assert client.put(f"/api/v1/me/likes/question/{hindi.translation_key}/").status_code in (
        200,
        201,
    )
    posted = client.post(f"{base}comments/", {"text": "बहुत अच्छा"}, format="json")
    assert posted.status_code == 201, posted.content
    assert posted.json()["author"]["name"] == short_name(user.full_name)
    assert Comment.objects.get().object_id == hindi.pk
    target = targets.resolve("question", hindi.translation_key)
    assert target is not None and target.path == f"/answers/{SLUG}"


@pytest.mark.parametrize("language", ["en", "hi"])
def test_share_is_recorded(hindi: QuestionPage, language: str) -> None:
    assert events.record("question", hindi.translation_key, "whatsapp", language) is not None
    assert events.content_path("question", hindi.translation_key) == f"/answers/{SLUG}"


def test_public_questions_is_one_row_per_question(hindi: QuestionPage) -> None:
    from qa.tests.factories import question, translate_question

    translate_question(question("How do I add fractions?", "add-fractions"))
    keys = list(public_questions().values_list("translation_key", flat=True))
    assert len(keys) == len(set(keys)) == 2
