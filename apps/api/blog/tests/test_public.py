"""The public rules and the language selection of lists (research R2, R13; ADR-0016)."""

import pytest

from blog import public
from blog.tests.factories import article, blog_index, translate

pytestmark = pytest.mark.django_db


def rows(language):
    return [(page.slug, page.shown_language, page.fallback) for page in public.listed(language)]


def test_one_row_per_article_in_each_language(pages):
    article("English only", "english-only")
    hindi = article("केवल हिंदी", "hindi-only", language="hi")
    both = article("Both languages", "both-languages")
    translate(both)

    en = rows("en")
    hi = rows("hi")
    assert ("english-only", "en", False) in en
    assert ("hindi-only", "hi", True) in en  # shown in Hindi with a badge
    assert ("both-languages", "en", False) in en
    assert ("english-only", "en", True) in hi
    assert ("hindi-only", "hi", False) in hi
    assert ("both-languages", "hi", False) in hi
    assert len(en) == len(hi) == 3
    assert hindi.published_at is not None


def test_unpublished_translation_falls_back(pages):
    both = article("Both languages", "both-languages")
    hi = translate(both)
    hi.unpublish()
    assert rows("hi") == [("both-languages", "en", True)]


def test_newest_first_by_original_publish_date(pages):
    old = article("Old", "old-one")
    article("New", "new-one")
    hi = translate(old)
    assert [p.slug for p in public.listed("en")] == ["new-one", "old-one"]
    hi.refresh_from_db()
    assert hi.published_at == old.published_at  # the translation sorts with its original


def test_draft_blog_hides_everything(db):
    from blog.tests.factories import blog_site

    blog_site(publish=False)
    assert not public.blog_live("en")
    assert list(public.public_articles()) == []
    assert list(public.listed("en")) == []


def test_draft_hindi_blog_hides_hindi_articles_and_lists(pages):
    article("English only", "english-only")
    article("केवल हिंदी", "hindi-only", language="hi")
    blog_index("hi").unpublish()
    assert rows("hi") == []
    assert rows("en") == [("english-only", "en", False)]
    assert public.article_for("hindi-only", "en") is None


def test_article_for_serves_the_other_language_with_fallback(pages):
    article("केवल हिंदी", "hindi-only", language="hi")
    found = public.article_for("hindi-only", "en")
    assert found is not None
    page, fallback = found
    assert page.locale.language_code == "hi" and fallback is True
    found = public.article_for("hindi-only", "hi")
    assert found is not None and found[1] is False
    assert public.article_for("missing", "en") is None


def test_original_is_the_first_created_version(pages):
    hindi_first = article("हिंदी पहले", "hindi-first", language="hi")
    english = translate(hindi_first, "en", title="Hindi first")
    found = public.original(hindi_first.translation_key)
    assert found is not None and found.pk == hindi_first.pk
    assert english.translation_key == hindi_first.translation_key


def test_filters(pages):
    from blog.tests.factories import author, category

    tips = category("Tips", "tips")
    asha = author()
    ravi = author("Ravi Kumar", "ravi-kumar")
    article("A", "a-one", category=tips, authors=(asha,), tags=("exams",))
    article("B", "b-two", authors=(ravi,))
    listed = public.listed("en")
    assert [p.slug for p in public.by_category(listed, "tips")] == ["a-one"]
    assert [p.slug for p in public.by_tag(listed, "exams")] == ["a-one"]
    assert [p.slug for p in public.by_author(listed, "ravi-kumar")] == ["b-two"]


def test_reading_minutes_are_derived(pages):
    long = article("Long", "long-read", words=1000)
    assert long.reading_minutes == 5
    short = article("Short", "short-read", words=10)
    assert short.reading_minutes == 1
    hindi = article("हिंदी", "hindi-read", language="hi", words=600)
    assert hindi.reading_minutes == 4  # 150 words a minute in Hindi


def test_renamed_article_redirects_in_both_languages(pages):
    from courses.redirects import resolve

    english = article("Old name", "old-name")
    hindi = article("पुराना नाम", "purana-naam", language="hi")
    for page, new in ((english, "new-name"), (hindi, "naya-naam")):
        page.slug = new
        page.save_revision().publish()
    assert resolve("/blog/old-name") == "/blog/new-name"
    assert resolve("/blog/purana-naam") == "/blog/naya-naam"
    english.unpublish()
    assert resolve("/blog/old-name") is None
