"""Slice 014 (FR-024, research R10): production gets the site's own pages, never demo content."""

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from wagtail.models import Page

from accounts.models import User
from cms.models import Footer, HomePage, LegalPage, NavigationMenu, SiteSettings
from courses.models import CoursePage, CoursesIndexPage
from donations.models import DonatePage
from engagement.models import Like
from qa.models import AnswersIndexPage, QuestionPage

pytestmark = pytest.mark.django_db

DEMO_SEEDS = [
    "seed_courses",
    "seed_engagement",
    "seed_donations",
    "seed_videos",
    "seed_ytsync",
    "seed_qa",
    "seed_search_volume",
    "seed_demo",
]


def _page_count() -> int:
    return Page.objects.count()


def test_setup_site_creates_the_site_pages_and_nothing_else():
    call_command("setup_site")

    assert HomePage.objects.filter(locale__language_code="en").live().exists()
    assert HomePage.objects.filter(locale__language_code="hi").live().exists()
    assert LegalPage.objects.live().exists()
    assert DonatePage.objects.live().exists()
    assert NavigationMenu.objects.exists()
    assert Footer.objects.exists()
    assert CoursesIndexPage.objects.filter(locale__language_code="en").live().exists()
    assert AnswersIndexPage.objects.filter(locale__language_code="en").live().exists()

    assert not CoursePage.objects.exists()
    assert not QuestionPage.objects.exists()
    assert not User.objects.exists()
    assert not Like.objects.exists()
    assert SiteSettings.load().upi_vpa == ""


def test_setup_site_is_idempotent():
    call_command("setup_site")
    pages = _page_count()
    call_command("setup_site")
    assert _page_count() == pages


@pytest.mark.parametrize("command", DEMO_SEEDS)
def test_demo_seeds_refuse_production(settings, command):
    settings.MOC_ENFORCE_PROD_CHECKS = True
    with pytest.raises(CommandError, match="production"):
        call_command(command)
