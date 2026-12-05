"""Preview cards and share events for the blog (T040): kinds `article` and `blog`."""

import pytest

from blog.tests.factories import article, author, blog_index, category, translate
from sharing import cards
from sharing.events import record
from sharing.render import render

pytestmark = pytest.mark.django_db


def test_article_card_has_category_badge_authors_and_cover(pages):
    page = article("Why fractions matter", "why-fractions", authors=(author(),))
    card = cards.article_card(page, "en")
    assert (card.kind, card.title, card.badge) == ("article", "Why fractions matter", "Study tips")
    assert card.byline == "Asha Verma" and card.picture == page.cover and card.free is False
    assert card.url.startswith(f"/og/article/{page.translation_key}/en-")
    assert render(card)[:2] == b"\xff\xd8"  # a JPEG


def test_a_hindi_reader_gets_the_hindi_version_or_the_original(pages):
    page = article("Why fractions matter", "why-fractions")
    assert cards.article_card(page, "hi").title == "Why fractions matter"
    translate(page, title="भिन्न क्यों ज़रूरी हैं")
    assert cards.article_card(page, "hi").title == "भिन्न क्यों ज़रूरी हैं"


def test_cards_made_before_018_keep_their_urls():
    old = cards.Card(kind="course", key="k", locale="en", title="A", badge="Course")
    assert (
        old.version
        == cards.Card(
            kind="course", key="k", locale="en", title="A", badge="Course", byline=""
        ).version
    )
    assert (
        old.version
        != cards.Card(
            kind="course", key="k", locale="en", title="A", badge="Course", byline="B"
        ).version
    )


def test_article_payload_uses_the_card_unless_a_social_image_is_uploaded(pages, anon):
    page = article("Why fractions matter", "why-fractions")
    image = anon.get("/api/v1/blog/articles/why-fractions/").json()["seo"]["image"]
    assert image["src"] == cards.article_card(page, "en").url


def test_blog_list_cards(pages, anon):
    category("Maths", "maths")
    home = anon.get("/api/v1/blog/").json()["seo"]["image"]["src"]
    assert home.startswith("/og/blog/home/en-")
    data = anon.get("/api/v1/blog/articles/", {"category": "maths"}).json()
    assert data["filter"]["seo"]["image"]["src"].startswith("/og/blog/category-maths/en-")
    card = cards.blog_card("category-maths", "en")
    assert card is not None and card.title == "Articles in Maths"
    assert cards.blog_card("category-nope", "en") is None


def test_resolution_follows_the_public_rules(pages):
    page = article("Why fractions matter", "why-fractions")
    draft = article("Draft", "draft-one", publish=False)
    assert cards.resolve_card("article", str(page.translation_key), "en") is not None
    assert cards.resolve_card("article", str(draft.translation_key), "en") is None
    assert cards.resolve_card("blog", "home", "en") is not None
    blog_index("en").unpublish()
    assert cards.resolve_card("blog", "home", "en") is None
    assert cards.resolve_card("article", str(page.translation_key), "en") is None


def test_share_events_for_articles_use_the_locale_less_path(pages):
    page = article("केवल हिंदी", "hindi-only", language="hi")
    event = record("article", page.translation_key, "whatsapp", "en")
    assert event is not None and event.campaign == "blog/hindi-only"
    draft = article("Draft", "draft-one", publish=False)
    assert record("article", draft.translation_key, "copy", "en") is None
