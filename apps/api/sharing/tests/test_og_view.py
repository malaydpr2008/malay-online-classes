"""The card image route (contracts/sharing-api.md, research R2, FR-004)."""

from __future__ import annotations

from pathlib import Path

import pytest
from django.conf import settings
from django.test import Client

from courses.tests.factories import course
from qa.tests.factories import answers_site
from sharing import cards

pytestmark = pytest.mark.django_db


@pytest.fixture
def algebra():
    answers_site()
    return course()


def test_current_card_is_rendered_once_and_cached(algebra):
    card = cards.course_card(algebra, "en")
    response = Client().get(card.url)
    assert response.status_code == 200
    assert response["Content-Type"] == "image/jpeg"
    assert response["Cache-Control"] == "public, max-age=31536000, immutable"
    stored = Path(settings.MEDIA_ROOT) / card.relative_file
    assert stored.read_bytes() == response.content
    assert Client().get(card.url).content == response.content


def test_old_versions_are_deleted_when_a_new_one_is_written(algebra):
    old = cards.course_card(algebra, "en")
    Client().get(old.url)
    algebra.title = "Algebra, step by step"
    algebra.save_revision().publish()
    algebra.refresh_from_db()
    new = cards.course_card(algebra, "en")
    assert new.url != old.url
    assert Client().get(new.url).status_code == 200
    files = sorted(p.name for p in (Path(settings.MEDIA_ROOT) / new.relative_file).parent.iterdir())
    assert files == [f"en-{new.version}.jpg"]


def test_outdated_version_redirects_to_the_current_card(algebra):
    card = cards.course_card(algebra, "en")
    response = Client().get(f"/og/course/{card.key}/en-0000000000.jpg")
    assert response.status_code == 301
    assert response["Location"] == card.url


def test_unknown_or_private_content_is_404(algebra):
    draft = course(title="Draft", slug="draft", publish=False)
    for url in (
        f"/og/course/{draft.translation_key}/en-0000000000.jpg",
        f"/og/bogus/{algebra.translation_key}/en-0000000000.jpg",
        "/og/site/nope/en-0000000000.jpg",
        f"/og/course/{algebra.translation_key}/fr-0000000000.jpg",
    ):
        assert Client().get(url).status_code == 404, url


def test_site_card(algebra):
    card = cards.site_card("courses", "hi")
    assert Client().get(card.url).status_code == 200


def test_only_get_and_head():
    assert Client().post("/og/site/home/en-0000000000.jpg").status_code == 405
