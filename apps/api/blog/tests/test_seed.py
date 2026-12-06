"""`seed_blog` (T013): the demo blog every later story, E2E and Lighthouse use."""

import pytest
from django.core.management import CommandError, call_command
from django.test import override_settings

from blog import public
from blog.models import ArticlePage, Author, BlogCategory, BlogIndexPage
from cms.blocks import ArticleBodyBlock
from courses.tests.factories import site

pytestmark = pytest.mark.django_db


@pytest.fixture
def seeded():
    site()
    call_command("seed_blog", verbosity=0)


def test_blogs_are_published_with_an_intro(seeded):
    blogs = BlogIndexPage.objects.all()
    assert [b.live for b in blogs] == [True, True]
    assert all(len(b.body) for b in blogs)


def test_snippets(seeded):
    assert BlogCategory.objects.filter(locale__language_code="en").count() == 6
    assert BlogCategory.objects.filter(locale__language_code="hi").count() == 6
    linked = Author.objects.get(slug="asha-verma", locale__language_code="en")
    assert linked.user is not None and linked.user.groups.filter(name="Writer").exists()
    assert Author.objects.filter(user=None, instructor=None, locale__language_code="en").exists()


def test_articles_in_every_language_mode(seeded):
    assert public.listed("en").count() >= 30
    hindi_only = ArticlePage.objects.get(slug="hindi-padhne-ki-aadat")
    assert hindi_only.locale.language_code == "hi"
    assert len(public.versions(hindi_only.translation_key)) == 1
    featured = ArticlePage.objects.get(slug="how-to-study-maths", locale__language_code="en")
    assert featured.featured and len(public.versions(featured.translation_key)) == 2
    assert public.listed("en").filter(fallback=True).exists()  # a Hindi-only article in English


def test_every_article_block_is_used(seeded):
    used = {block.block_type for page in ArticlePage.objects.all() for block in page.body}
    # placements need a saved block (the layout sample makes one; cms/tests/test_saved_block.py)
    assert set(ArticleBodyBlock().child_blocks) - {"saved_block"} <= used


def test_a_scheduled_article_is_not_live(seeded):
    scheduled = ArticlePage.objects.get(slug="coming-soon-exam-calendar")
    assert not scheduled.live and scheduled.get_latest_revision().approved_go_live_at


def test_one_article_has_no_headings(seeded):
    page = ArticlePage.objects.get(slug="a-short-note-on-rest", locale__language_code="en")
    assert all("<h2" not in str(block.value) for block in page.body)


def test_idempotent(seeded):
    before = ArticlePage.objects.count()
    call_command("seed_blog", verbosity=0)
    assert ArticlePage.objects.count() == before


@override_settings(MOC_ENFORCE_PROD_CHECKS=True)
def test_refuses_production():
    with pytest.raises(CommandError):
        call_command("seed_blog", verbosity=0)
