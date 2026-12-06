"""The article form (T025, T030): one address per article in both blogs, templates, own author."""

import pytest
from django.contrib.auth import get_user_model
from wagtail.test.utils.form_data import inline_formset, nested_form_data, streamfield

from accounts import roles
from blog.forms import SLUG_TAKEN
from blog.models import ArticlePage
from blog.tests.factories import article, author, blog_index
from cms.tests.factories import staff_client

pytestmark = pytest.mark.django_db


def add(client, language, slug, **fields):
    data = nested_form_data(
        {
            "title": fields.pop("title", slug.replace("-", " ").title()),
            "slug": slug,
            "start_from": fields.pop("start_from", ""),
            "dek": "",
            "cover_alt": "",
            "body": streamfield([]),
            "article_authors": inline_formset([]),
            "article_tags": inline_formset([]),
            "allow_comments": "on",
            **fields,
        }
    )
    url = f"/cms-admin/pages/add/blog/articlepage/{blog_index(language).pk}/"
    return client.post(url, data)


def test_a_slug_is_one_article_across_both_blogs(pages):
    article("English only", "shared-slug")  # an English-only article
    client = staff_client("editor@x.com", roles.CONTENT_EDITOR)
    response = add(client, "hi", "shared-slug")  # a different, Hindi-only article
    assert response.status_code == 200 and SLUG_TAKEN in response.content.decode()
    assert not ArticlePage.objects.filter(slug="shared-slug", locale__language_code="hi").exists()


def test_reserved_slugs_are_refused(pages):
    client = staff_client("editor@x.com", roles.CONTENT_EDITOR)
    response = add(client, "en", "category")
    assert response.status_code == 200 and "used by the blog" in response.content.decode()


def test_a_template_fills_the_body_and_the_writer_is_the_author(pages):
    client = staff_client("writer@x.com", roles.WRITER)
    writer = get_user_model().objects.get(email="writer@x.com")
    profile = author("Writer Person", "writer-person", user=writer)
    response = add(client, "en", "from-template", start_from="tutorial")
    assert response.status_code == 302, response.content.decode()[:500]
    page = ArticlePage.objects.get(slug="from-template")
    assert len(page.get_latest_revision_as_object().body) > 0
    assert [a.author_id for a in page.get_latest_revision_as_object().article_authors.all()] == [
        profile.pk
    ]


def test_a_draft_needs_only_a_title(pages):
    """What the browser sends for a new article (FR-024): the one empty author row the panel shows
    and no slug when the title field never lost focus. A writer without a profile can save it."""
    client = staff_client("new-writer@x.com", roles.WRITER)
    response = add(
        client,
        "en",
        "",
        title="Only A Title",
        article_authors=inline_formset([{"author": ""}], min=1),
    )
    assert response.status_code == 302, response.content.decode()[:800]
    page = ArticlePage.objects.get(title="Only A Title")
    assert page.slug == "only-a-title" and not page.live
    assert page.get_latest_revision_as_object().article_authors.count() == 0


def test_submitting_still_needs_an_author(pages):
    client = staff_client("new-writer@x.com", roles.WRITER)
    response = add(
        client,
        "en",
        "needs-author",
        **{"action-submit": "Submit"},
        article_authors=inline_formset([{"author": ""}], min=1),
    )
    assert response.status_code == 200
    assert not ArticlePage.objects.filter(slug="needs-author").exists()


def test_a_hindi_title_saves_without_typing_a_slug(pages):
    """Slice 018b US4: the admin proposes a Devanagari slug for a Hindi title (or none); the article
    gets a readable English one, made free with -2 when another article has it."""
    article("Taken", "padhne-ki-aadat-kaise-banaen")
    client = staff_client("hindi-writer@x.com", roles.WRITER)
    for proposed in ("", "पढ़ने-की-आदत-कैसे-बनाएँ"):
        response = add(
            client,
            "hi",
            proposed,
            title="पढ़ने की आदत कैसे बनाएँ",
            article_authors=inline_formset([{"author": ""}], min=1),
        )
        assert response.status_code == 302, response.content.decode()[:800]
    slugs = ArticlePage.objects.filter(locale__language_code="hi").values_list("slug", flat=True)
    assert sorted(slugs) == ["padhne-ki-aadat-kaise-banaen-2", "padhne-ki-aadat-kaise-banaen-3"]


def test_a_typed_devanagari_slug_is_still_refused(pages):
    client = staff_client("hindi-writer@x.com", roles.WRITER)
    response = add(client, "hi", "मेरा-लेख", title="पढ़ने की आदत")
    assert response.status_code == 200
    assert "Use English letters, digits and hyphens only" in response.content.decode()
