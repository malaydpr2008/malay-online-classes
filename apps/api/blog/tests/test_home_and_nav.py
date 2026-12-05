"""The blog in the site chrome and on the home page (T043): hidden while the blog is a draft."""

import pytest
from django.core.management import call_command
from django.test import Client

from blog.models import BlogIndexPage
from blog.tests.factories import article

pytestmark = pytest.mark.django_db


def site(locale="en"):
    return Client().get("/api/v1/cms/site/", {"locale": locale}).json()


def home(locale="en"):
    response = Client().get("/api/v1/cms/pages/resolve/", {"path": "/", "locale": locale})
    return response.json()["body"]


def labels(items):
    return [item["label"] for item in items]


@pytest.fixture
def seeded(db):
    call_command("seed_cms", verbosity=0)  # creates /blog en + hi as drafts


def publish_blogs():
    for page in BlogIndexPage.objects.all():
        page.save_revision().publish()


def blog_row(locale="en"):
    return next(b for b in home(locale) if b["type"] == "article_list")["value"]


def test_the_blog_link_and_row_stay_hidden_while_the_blog_is_a_draft(seeded):
    assert "Blog" not in labels(site()["navigation"])
    assert blog_row()["cards"] == []


def test_once_live_blog_follows_answers_and_the_home_shows_three_articles(seeded):
    publish_blogs()
    for n in range(4):
        article(f"Article {n}", f"article-{n}", words=10)
    navigation = labels(site()["navigation"])
    assert navigation.index("Blog") == navigation.index("Answers") + 1
    assert "ब्लॉग" in labels(site("hi")["navigation"])
    row = blog_row()
    assert row["heading"] == "From the blog" and len(row["cards"]) == 3
    assert row["more_href"] == "/blog"
    assert blog_row("hi")["heading"] == "ब्लॉग से"


def test_the_row_comes_after_the_courses_and_before_the_institute_band(seeded):
    types = [b["type"] for b in home()]
    row = types.index("article_list")
    assert types[row - 1] == "course_carousel" and types[row + 1] == "heading"  # the band starts
