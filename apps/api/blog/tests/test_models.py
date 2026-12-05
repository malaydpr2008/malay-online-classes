"""Model rules (T004, T005, T007): one blog per language at /blog, unique slugs, derived fields."""

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from wagtail.models import Locale

from blog.models import ArticlePage, BlogCategory, BlogIndexPage
from blog.tests.factories import article, blog_index, category, translate

pytestmark = pytest.mark.django_db


def test_the_blog_lives_at_blog_once_per_language(pages):
    blog = blog_index("en")
    blog.slug = "news"
    with pytest.raises(ValidationError):
        blog.full_clean()
    second = BlogIndexPage(title="Blog 2", slug="blog", locale=blog.locale)
    with pytest.raises(ValidationError):
        second.clean()


def test_category_slugs_are_unique_per_language(pages):
    category("Tips", "tips")
    with pytest.raises(IntegrityError), transaction.atomic():
        BlogCategory.objects.create(
            name="Other", slug="tips", locale=Locale.objects.get(language_code="en")
        )
    assert category("टिप्स", "tips", language="hi").pk  # the same slug in Hindi is fine


def test_hindi_reads_slower(pages):
    english = article("English", "english-one", words=600)
    hindi = article("हिंदी", "hindi-one", language="hi", words=600)
    assert (english.reading_minutes, hindi.reading_minutes) == (3, 4)


def test_reading_minutes_are_never_zero(pages):
    assert article("Tiny", "tiny-one", words=1).reading_minutes == 1


def test_published_at_is_set_once(pages):
    page = article("Once", "once-one")
    first = page.published_at
    assert first is not None
    page.title = "Once, edited"
    page.save_revision().publish()
    page.refresh_from_db()
    assert page.published_at == first


def test_a_translation_sorts_by_the_original_date(pages):
    page = article("Original", "original-one")
    hindi = translate(page)
    assert hindi.published_at == page.published_at


def test_derived_fields_are_not_editable():
    fields = {f.name: f for f in ArticlePage._meta.get_fields() if hasattr(f, "editable")}
    assert not fields["reading_minutes"].editable and not fields["published_at"].editable
