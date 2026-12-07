"""The blog read API (contracts/api.md): shapes, paging, filters, languages and privacy."""

import json

import pytest
from django.contrib.auth import get_user_model

from blog.tests.factories import article, author, blog_index, category, translate

pytestmark = pytest.mark.django_db

CARD_KEYS = {
    "key", "slug", "path", "title", "dek", "cover", "category", "authors", "published_at",
    "reading_minutes", "shown_language", "fallback", "like_count",
}  # fmt: skip


def get(client, url, **params):
    return client.get(url, params)


def test_home_payload(anon, pages):
    tips = category("Tips", "tips")
    article("Old", "old-one", category=tips, tags=("exams",))
    featured = article("Featured", "featured-one", featured=True, tags=("exams", "maths"))
    article("Newest", "newest-one")
    data = get(anon, "/api/v1/blog/").json()
    assert data["featured"]["slug"] == featured.slug  # featured wins over newer articles
    assert {c["slug"]: c["count"] for c in data["categories"]} == {"tips": 1, "study-tips": 2}
    assert data["tags"][0] == {"slug": "exams", "name": "Exams", "count": 2}
    assert data["feed_url"] == "/blog/feed.xml"
    assert set(data["featured"]) == CARD_KEYS
    assert get(anon, "/api/v1/blog/", locale="hi").json()["feed_url"] == "/hi/blog/feed.xml"


def test_newest_is_featured_when_none_is(anon, pages):
    article("Old", "old-one")
    article("Newest", "newest-one")
    assert get(anon, "/api/v1/blog/").json()["featured"]["slug"] == "newest-one"


def test_paging(anon, pages):
    for n in range(14):
        article(f"Article number {n}", f"article-{n}", words=50)
    first = get(anon, "/api/v1/blog/articles/").json()
    assert (first["count"], first["page"], first["pages"]) == (14, 1, 2)
    assert [r["slug"] for r in first["results"]][:2] == ["article-13", "article-12"]
    second = get(anon, "/api/v1/blog/articles/", page=2).json()
    assert [r["slug"] for r in second["results"]] == ["article-1", "article-0"]
    assert get(anon, "/api/v1/blog/articles/", page=3).status_code == 404


def test_empty_blog_has_one_empty_page(anon, pages):
    data = get(anon, "/api/v1/blog/articles/").json()
    assert (data["count"], data["pages"], data["results"]) == (0, 1, [])
    assert get(anon, "/api/v1/blog/articles/", page=2).status_code == 404


def test_filters(anon, pages):
    tips = category("Tips", "tips")
    ravi = author("Ravi Kumar", "ravi-kumar", bio="Teaches physics")
    article("A", "a-one", category=tips, tags=("exams",))
    article("B", "b-two", authors=(ravi,))
    data = get(anon, "/api/v1/blog/articles/", category="tips").json()
    assert [r["slug"] for r in data["results"]] == ["a-one"]
    assert data["filter"]["name"] == "Tips"
    data = get(anon, "/api/v1/blog/articles/", author="ravi-kumar").json()
    expected = {"slug": "ravi-kumar", "name": "Ravi Kumar", "photo": None, "bio": "Teaches physics"}
    assert data["filter"]["author"] == expected
    tagged = get(anon, "/api/v1/blog/articles/", tag="exams").json()["results"]
    assert [r["slug"] for r in tagged] == ["a-one"]
    assert get(anon, "/api/v1/blog/articles/", category="nope").status_code == 404
    assert get(anon, "/api/v1/blog/articles/", category="tips", tag="exams").status_code == 404


def test_known_filter_without_articles_is_an_empty_list(anon, pages):
    category("Empty", "empty-one")
    data = get(anon, "/api/v1/blog/articles/", category="empty-one").json()
    assert data["count"] == 0 and data["filter"]["slug"] == "empty-one"


def test_article_detail(anon, pages):
    page = article("How to study", "how-to-study", tags=("exams",))
    data = get(anon, "/api/v1/blog/articles/how-to-study/").json()
    assert data["title"] == "How to study" and data["fallback"] is False
    assert data["toc"] == [{"id": "first", "text": "First", "level": 2}]
    assert data["body"][0]["value"]["body"].startswith('<h2 id="first">')
    assert data["translations"] == [{"locale": "en", "path": "/blog/how-to-study"}]
    assert data["updated_at"] is None and data["original_language"] == "en"
    assert data["tags"] == [{"slug": "exams", "name": "Exams"}]
    assert data["key"] == str(page.translation_key)
    assert get(anon, "/api/v1/blog/articles/missing/").status_code == 404


def test_one_language_article_in_the_other_language(anon, pages):
    article("केवल हिंदी", "hindi-only", language="hi")
    data = get(anon, "/api/v1/blog/articles/hindi-only/", locale="en").json()
    assert (data["shown_language"], data["fallback"]) == ("hi", True)
    assert data["translations"] == [{"locale": "hi", "path": "/blog/hindi-only"}]
    listed = get(anon, "/api/v1/blog/articles/", locale="en").json()["results"]
    assert listed[0]["fallback"] is True and listed[0]["title"] == "केवल हिंदी"


def test_hindi_lists_show_every_article_in_the_best_language(anon, pages):
    both = article("Both", "both-languages")
    translate(both, title="दोनों")
    article("English only", "english-only")
    rows = {
        r["slug"]: r for r in get(anon, "/api/v1/blog/articles/", locale="hi").json()["results"]
    }
    assert (rows["english-only"]["shown_language"], rows["english-only"]["fallback"]) == (
        "en",
        True,
    )
    assert rows["english-only"]["title"] == "English only"
    assert (rows["both-languages"]["title"], rows["both-languages"]["fallback"]) == ("दोनों", False)


def test_bilingual_article_lists_both_versions(anon, pages):
    both = article("Both", "both-languages")
    translate(both)
    data = get(anon, "/api/v1/blog/articles/both-languages/", locale="hi").json()
    assert data["shown_language"] == "hi" and data["fallback"] is False
    assert [t["locale"] for t in data["translations"]] == ["en", "hi"]


def test_draft_blog_is_not_found(anon, pages):
    article("Hidden", "hidden-one")
    blog_index("en").unpublish()
    assert get(anon, "/api/v1/blog/").status_code == 404
    assert get(anon, "/api/v1/blog/articles/").status_code == 404
    assert get(anon, "/api/v1/blog/articles/hidden-one/").status_code == 404


def test_no_private_author_data(anon, pages):
    staff = get_user_model().objects.create_user(
        email="writer@example.com", password="x-Pass-12345", full_name="Asha Verma"
    )
    linked = author("Asha Verma", "asha-linked", user=staff)
    article("Private", "private-one", authors=(linked,))
    text = json.dumps(get(anon, "/api/v1/blog/articles/private-one/").json())
    assert "writer@example.com" not in text
    assert '"user"' not in text and '"instructor"' not in text
    data = get(anon, "/api/v1/blog/articles/private-one/").json()
    assert set(data["authors"][0]) == {"slug", "name", "photo", "bio"}


def test_list_query_count_does_not_grow(anon, pages):
    from django.core.cache import cache
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    def queries() -> int:
        get(anon, "/api/v1/blog/articles/")  # renditions are made on the first request
        cache.clear()  # measure the real work, not a cached response
        with CaptureQueriesContext(connection) as captured:
            get(anon, "/api/v1/blog/articles/")
        return len(captured.captured_queries)

    for n in range(3):
        article(f"Few {n}", f"few-{n}", words=20)
    few = queries()
    for n in range(20):
        article(f"Many {n}", f"many-{n}", words=20)
    assert queries() <= few


def test_feed_falls_back_to_the_other_language_both_ways(anon, pages):
    """No article drops out of a feed for language (owner, 2026-12-08): each language's feed has
    every article once, in its own version where there is one, else the other language's."""
    both = article("Both", "both-languages")
    translate(both, title="दोनों")
    article("English only", "english-only")
    article("केवल हिंदी", "hindi-only", language="hi")
    hindi = get(anon, "/api/v1/blog/feed/", locale="hi").json()
    assert {i["title"] for i in hindi["items"]} == {"केवल हिंदी", "दोनों", "English only"}
    links = {i["title"]: i["link"] for i in hindi["items"]}
    assert links["English only"] == "/hi/blog/english-only" and hindi["link"] == "/hi/blog"
    english = get(anon, "/api/v1/blog/feed/").json()
    assert {i["title"] for i in english["items"]} == {"Both", "English only", "केवल हिंदी"}
    assert {i["title"]: i["link"] for i in english["items"]}["केवल हिंदी"] == "/blog/hindi-only"
    assert {i["title"]: i["authors"] for i in english["items"]}["English only"] == ["Asha Verma"]


def test_feed_links_open_the_fallback_article(anon, pages):
    article("English only", "english-only")
    article("केवल हिंदी", "hindi-only", language="hi")
    assert get(anon, "/api/v1/blog/articles/english-only/", locale="hi").status_code == 200
    assert get(anon, "/api/v1/blog/articles/hindi-only/").status_code == 200


def test_feed_keeps_the_latest_fifty(anon, pages):
    for n in range(52):
        article(f"Feed {n}", f"feed-{n}", words=10)
    items = get(anon, "/api/v1/blog/feed/").json()["items"]
    assert len(items) == 50 and items[0]["title"] == "Feed 51"


def test_draft_blog_has_an_empty_feed(anon, pages):
    article("Hidden", "hidden-one")
    blog_index("en").unpublish()
    data = get(anon, "/api/v1/blog/feed/").json()
    assert data["items"] == [] and data["title"] == "Blog"
