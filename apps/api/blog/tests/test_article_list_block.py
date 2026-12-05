"""Block #37 Article list (T042): one payload per source, public articles only."""

import pytest
from django.utils import translation
from wagtail.blocks import StructBlockValidationError

from blog.tests.factories import article, blog_index, category, translate
from cms.blocks.article_list import ArticleListBlock
from cms.tests.test_blocks import check_against_schema
from courses.models import Tag

pytestmark = pytest.mark.django_db

BLOCK = ArticleListBlock()


def payload(language="en", **fields):
    value = BLOCK.to_python(
        {"source": "latest", "count": 3, "layout": "grid", "more_link": True, **fields}
    )
    with translation.override(language):
        return BLOCK.get_api_representation(value)


def slugs(data):
    return [card["slug"] for card in data["cards"]]


def test_latest_has_the_newest_cards_and_the_documented_shape(pages):
    for n in range(4):
        article(f"Article {n}", f"article-{n}", words=10)
    data = payload()
    check_against_schema(data, "ArticleListBlock")
    assert slugs(data) == ["article-3", "article-2", "article-1"]
    assert data["more_href"] == "/blog"


def test_category_and_tag_sources(pages):
    maths = category("Maths", "maths")
    article("In maths", "in-maths", category=maths)
    article("Tagged", "tagged-one", tags=("revision",))
    article("Other", "other-one")
    data = payload(source="category", category=maths.pk)
    assert slugs(data) == ["in-maths"] and data["more_href"] == "/blog/category/maths"
    tag = Tag.objects.get(slug="revision")
    data = payload(source="tag", tag=tag.pk)
    assert slugs(data) == ["tagged-one"] and data["more_href"] == "/blog/tag/revision"


def test_manual_keeps_the_order_and_drops_non_public_articles(pages):
    first = article("First", "first-one")
    second = article("Second", "second-one")
    draft = article("Draft", "draft-one", publish=False)
    data = payload(source="manual", articles=[second.pk, draft.pk, first.pk])
    assert slugs(data) == ["second-one", "first-one"]


def test_the_readers_language_version(pages):
    page = article("Both", "both-languages")
    translate(page, title="दोनों")
    assert payload("hi")["cards"][0]["title"] == "दोनों"


def test_a_draft_blog_gives_no_cards_and_no_link(pages):
    article("One", "one-article")
    blog_index("en").unpublish()
    data = payload()
    assert data["cards"] == [] and data["more_href"] is None


def test_a_source_needs_its_choice():
    with pytest.raises(StructBlockValidationError):
        BLOCK.clean(BLOCK.to_python({"source": "category", "count": 3, "layout": "grid"}))
