"""The blog sitemap section (T041): live articles with exactly their languages, list pages."""

import pytest
from django.test import Client

from blog.tests.factories import article, author, blog_index, category, translate
from sharing import sitemap

pytestmark = pytest.mark.django_db


def entries(page=None):
    params = {"page": page} if page else {}
    response = Client().get("/api/v1/seo/sitemap/blog/", params)
    assert response.status_code == 200, response.content
    return {entry["path"]: entry for entry in response.json()["entries"]}


def test_articles_are_listed_in_their_own_languages(pages):
    both = article("Both", "both-languages", tags=("basics",))
    translate(both, title="दोनों")
    article("English only", "english-only", authors=(author("Ravi Kumar", "ravi-kumar"),))
    article("केवल हिंदी", "hindi-only", language="hi")
    article("Draft", "draft-one", publish=False)
    article("Hidden", "hidden-one", noindex=True)
    found = entries()
    assert found["/blog/both-languages"]["locales"] == ["en", "hi"]
    assert found["/blog/english-only"]["locales"] == ["en"]
    assert found["/blog/hindi-only"]["locales"] == ["hi"]  # never the English fallback URL
    assert "/blog/draft-one" not in found and "/blog/hidden-one" not in found
    assert found["/blog"]["locales"] == ["en", "hi"] and found["/blog"]["lastmod"]
    assert {"/blog/category/study-tips", "/blog/tag/basics", "/blog/author/ravi-kumar"} <= set(
        found
    )
    assert found["/blog/both-languages"]["lastmod"]


def test_empty_categories_are_not_listed(pages):
    category("Empty", "empty-one")
    article("One", "one-article")
    assert "/blog/category/empty-one" not in entries()


def test_a_draft_blog_has_an_empty_section(pages):
    article("One", "one-article")
    blog_index("en").unpublish()
    blog_index("hi").unpublish()
    assert sitemap.blog_section() == []
    names = [s["name"] for s in Client().get("/api/v1/seo/sitemap/").json()["sections"]]
    assert "blog" not in names


def test_only_the_live_blog_language_lists_the_home(pages):
    article("One", "one-article")
    blog_index("hi").unpublish()
    assert entries()["/blog"]["locales"] == ["en"]


def test_a_large_section_is_split(pages, monkeypatch):
    for n in range(3):
        article(f"Article {n}", f"article-{n}", words=10)
    monkeypatch.setattr(sitemap, "SITEMAP_PAGE_SIZE", 2)
    total = len(sitemap.blog_section())
    assert (
        sum(len(entries(page)) for page in range(1, sitemap.page_count(sitemap.blog_section()) + 1))
        == total
    )
