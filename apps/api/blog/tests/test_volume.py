"""`seed_blog --volume N` (T045, research R15): generated articles for timing, a valid page tree."""

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from wagtail.models import Page

from blog import public
from blog.models import ArticlePage
from courses.tests.factories import site

pytestmark = pytest.mark.django_db


def list_queries() -> int:
    Client().get("/api/v1/blog/articles/")  # renditions are made on the first request
    cache.clear()
    with CaptureQueriesContext(connection) as captured:
        assert Client().get("/api/v1/blog/articles/", {"page": 2}).status_code == 200
    return len(captured.captured_queries)


def test_volume_adds_articles_in_every_language_mode_and_tops_up():
    site()
    call_command("seed_blog", verbosity=0)
    before = list_queries()
    call_command("seed_blog", "--volume", "30", verbosity=0)
    generated = ArticlePage.objects.filter(slug__startswith="vol-")
    assert generated.filter(locale__language_code="en").count() == 20  # en-only + bilingual
    assert generated.filter(locale__language_code="hi").count() == 20  # hi-only + bilingual
    assert generated.filter(live=True).count() == 40
    assert public.listed("en").filter(slug__startswith="vol-").count() == 30
    call_command("seed_blog", "--volume", "33", verbosity=0)
    assert public.listed("en").filter(slug__startswith="vol-").count() == 33
    # the tree is valid and lists don't grow with the number of articles
    assert Page.find_problems() == ([], [], [], [], [])
    assert list_queries() <= before
