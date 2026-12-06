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


def test_setup_site_carries_the_partner_institute_and_the_band():
    """016 research R9: the owner's facts reach production; 017: /institute goes live once."""
    from institute.models import InstitutePage, PartnerInstitute

    call_command("setup_site")
    call_command("setup_site")

    page = InstitutePage.objects.get(locale__language_code="en")
    assert page.live and page.slug == "institute"
    assert PartnerInstitute.objects.count() == 2
    assert PartnerInstitute.objects.get(locale__language_code="en").whatsapp == "919468739118"
    home = HomePage.objects.get(locale__language_code="en")
    types = [block["type"] for block in home.body.raw_data]
    assert types[5:9] == ["heading", "stats", "instructor_spotlight", "cta_banner"]


def test_setup_site_never_overwrites_a_home_a_person_saved(django_user_model):
    """A home only the setup ever saved follows the default (017 FR-003a, test_setup_publish)."""
    call_command("setup_site")
    home = HomePage.objects.get(locale__language_code="en")
    home.body = []
    home.save_revision(user=django_user_model.objects.create(email="owner@example.com")).publish()
    call_command("setup_site")
    home.refresh_from_db()
    assert list(home.body.raw_data) == []


def test_setup_site_backfills_snippet_copies_and_reports_them(capsys):
    """018b US2 (FR-009): every deploy creates the missing other-language copies, once."""
    from wagtail.models import Locale

    from courses.models import Tag

    tag = Tag.objects.create(locale=Locale.objects.get(language_code="en"), name="Art", slug="art")

    call_command("setup_site")
    assert "Snippet translations: created" in capsys.readouterr().out
    assert tag.get_translation_or_none(Locale.objects.get(language_code="hi")) is not None
    call_command("setup_site")
    assert Tag.objects.count() == 2
