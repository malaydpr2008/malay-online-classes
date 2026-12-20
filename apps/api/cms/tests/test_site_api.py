"""FR-014 / FR-015: site chrome per language (navigation, footer, announcement, settings)."""

from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone
from wagtail.models import Locale

from cms.models import Announcement, Footer, NavigationMenu, SiteSettings

from .factories import build_site, link

pytestmark = pytest.mark.django_db


def site(locale: str = "en"):
    response = Client().get("/api/v1/cms/site/", {"locale": locale})
    assert response.status_code == 200
    return response.json()


def locale(code: str) -> Locale:
    return Locale.objects.get(language_code=code)


def test_empty_site_has_defaults():
    data = site()
    assert data["navigation"] == [] and data["footer"] is None and data["announcement"] is None
    assert "like_threshold" not in data["settings"]  # the server decides (006 research R5)


def test_navigation_per_language_with_english_fallback():
    pages = build_site()
    NavigationMenu.objects.create(
        locale=locale("en"),
        items=[{"type": "link", "value": link("About", page=pages["about"].pk)},
               {"type": "link", "value": link("Courses", "/courses")}],
    )  # fmt: skip
    assert site()["navigation"] == [
        {"label": "About", "href": "/about", "external": False},
        {"label": "Courses", "href": "/courses", "external": False},
    ]
    assert [item["label"] for item in site("hi")["navigation"]] == ["About", "Courses"]  # fallback
    NavigationMenu.objects.create(
        locale=locale("hi"), items=[{"type": "link", "value": link("कोर्स", "/courses")}]
    )
    assert [item["label"] for item in site("hi")["navigation"]] == ["कोर्स"]


def test_footer_and_settings():
    Footer.objects.create(
        locale=locale("en"),
        about="Free classes",
        copyright="© {year} MOC",
        columns=[
            {"type": "column", "value": {"title": "Learn", "links": [link("Courses", "/courses")]}}
        ],
    )
    settings = SiteSettings.load()
    settings.whatsapp = "919876543210"
    settings.save()
    data = site()
    assert data["footer"]["columns"] == [
        {"title": "Learn", "links": [{"label": "Courses", "href": "/courses", "external": False}]}
    ]
    assert data["settings"]["whatsapp"] == "919876543210"


def test_newest_active_announcement_wins_and_window_is_respected():
    now = timezone.now()
    common = {"locale": locale("en"), "ends_at": now + timedelta(days=1)}
    Announcement.objects.create(message="old", starts_at=now - timedelta(days=2), **common)
    Announcement.objects.create(
        message="new",
        starts_at=now - timedelta(hours=1),
        link_label="Apply",
        link_url="/institute",
        **common,
    )
    Announcement.objects.create(message="future", starts_at=now + timedelta(hours=1), **common)
    Announcement.objects.create(
        message="past",
        starts_at=now - timedelta(days=3),
        locale=locale("en"),
        ends_at=now - timedelta(days=1),
    )
    data = site()["announcement"]
    assert data["message"] == "new"
    assert data["link"] == {"label": "Apply", "href": "/institute", "external": False}
    assert data["level"] == "info" and data["dismissible"] is True and data["id"]


def test_upi_payload_is_null_without_a_upi_id():
    assert site()["settings"]["upi"] is None


def test_upi_payload_comes_from_site_settings():
    settings = SiteSettings.load()
    settings.upi_vpa = "malay@okaxis"
    settings.upi_payee_name = "Malay Classes"
    settings.save()
    upi = site("hi")["settings"]["upi"]
    assert upi["vpa"] == "malay@okaxis"
    assert upi["link"].startswith("upi://pay?pa=malay@okaxis&pn=Malay%20Classes&cu=INR")
    assert upi["qr_text"] == upi["link"]
    assert [app["id"] for app in upi["apps"]] == ["gpay", "phonepe", "paytm", "other"]
    assert upi["prefill_amounts"] is False


def test_institute_is_null_without_a_partner_record():
    assert site()["institute"] is None
    assert site("hi")["institute"] is None


def test_institute_contact_per_language():
    """Slice 016 contracts/site-api.md: the partner institute, apart from the site's own contact."""
    import datetime

    from institute.models import PartnerInstitute

    english = PartnerInstitute.objects.create(
        locale=locale("en"),
        name="Shreeji Tutorials",
        whatsapp="919468739118",
        opens_at=datetime.time(10),
        closes_at=datetime.time(20),
    )
    hindi = english.copy_for_translation(locale("hi"))
    hindi.name = "श्रीजी ट्यूटोरियल्स"
    hindi.whatsapp_message = "नमस्ते"
    hindi.save()

    data = site("hi")
    assert data["institute"] == {
        "name": "श्रीजी ट्यूटोरियल्स",
        "address": "",
        "phone": "",
        "whatsapp_href": "https://wa.me/919468739118?text="
        "%E0%A4%A8%E0%A4%AE%E0%A4%B8%E0%A5%8D%E0%A4%A4%E0%A5%87",  # "नमस्ते"
        "tel_href": None,
        "directions_href": None,
        "hours": {"opens": "10:00", "closes": "20:00", "days": []},
    }
    assert data["settings"]["whatsapp"] == ""  # the site's own contact is untouched (FR-012)
    assert site()["institute"]["name"] == "Shreeji Tutorials"


def test_sections_say_which_doors_have_content():
    """026b FR-005: the menus leave out sections with nothing public."""
    from blog.tests.factories import article, blog_site
    from courses.tests import factories as courses
    from qa.tests.factories import question

    empty = {"courses": False, "paths": False, "answers": False, "blog": False}
    assert site()["sections"] == empty
    blog_site()  # the site with both blogs, the courses and answers sections come with their pages
    courses.course(publish=False)
    question(publish=False)
    assert site()["sections"] == empty  # drafts are not doors
    courses.course(title="Geometry", slug="geometry")
    question(title="Why is the sky blue?", slug="why-sky-blue")
    article()
    data = site("hi")["sections"]  # either language counts (018d)
    assert data == {"courses": True, "paths": False, "answers": True, "blog": True}
