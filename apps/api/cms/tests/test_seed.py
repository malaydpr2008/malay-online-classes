"""FR-026: the seed creates the default content once, in both languages."""

import pytest
from django.core.management import call_command
from django.test import Client

from cms.models import Footer, HomePage, LegalPage, NavigationMenu, StandardPage
from cms.seed_content import LEGAL_VERSION, plain_body

pytestmark = pytest.mark.django_db

# 016 contracts/home-composition.md: rows 2 to 11, the band is 6a to 6d
HOME_ORDER = [
    "hero",
    "stats",
    "continue_learning",
    "course_carousel",
    "article_list",  # slice 018: "From the blog" (empty while the blog is a draft)
    "heading",
    "stats",
    "instructor_spotlight",
    "cta_banner",
    "path_showcase",
    "qa_highlights",
    "testimonials",
    "upi_donation",
    "faq",
]
BAND = slice(5, 9)


def resolve(path, locale="en"):
    return Client().get("/api/v1/cms/pages/resolve/", {"path": path, "locale": locale}).json()


def test_seed_creates_home_legal_and_chrome_and_is_idempotent():
    call_command("seed_cms")
    call_command("seed_cms")
    assert HomePage.objects.count() == 2
    assert LegalPage.objects.count() == 4
    assert NavigationMenu.objects.count() == 2 and Footer.objects.count() == 2
    nav = NavigationMenu.objects.order_by("locale__language_code")
    assert nav[0].translation_key == nav[1].translation_key  # linked translations

    en = resolve("/")
    assert [b["type"] for b in en["body"]] == HOME_ORDER
    assert en["body"][-2]["value"]["variant"] == "compact"
    assert en["seo"]["title"].startswith("Free video and text courses")
    hi = resolve("/", "hi")
    assert hi["fallback"] is False
    assert hi["body"][0]["value"]["title"].startswith("अपनी भाषा")
    privacy = resolve("/legal/privacy", "hi")
    assert privacy["page_type"] == "legal" and privacy["legal"]["version"] == LEGAL_VERSION


def test_older_legal_texts_are_replaced_once_and_the_contact_page_is_added():
    """The final texts of 2026-12-11, on a site made with the first ones."""
    call_command("seed_cms")
    StandardPage.objects.get(slug="contact", locale__language_code="en").delete()
    StandardPage.objects.filter(slug="contact").delete()
    for footer in Footer.objects.all():
        raw = [dict(column) for column in footer.columns.raw_data]
        for column in raw:
            links = column["value"]["links"]
            column["value"]["links"] = [link for link in links if link["url"] != "/contact"]
        footer.columns = raw
        footer.save()
    for page in LegalPage.objects.all():
        page.version, page.body = "0.1", plain_body(["Draft"])
        page.save_revision().publish()

    call_command("seed_cms")
    for locale, label in (("en", "Contact"), ("hi", "संपर्क")):
        privacy = resolve("/legal/privacy", locale)
        assert privacy["legal"]["version"] == LEGAL_VERSION and privacy["fallback"] is False
        text = str(privacy["body"])
        assert "Telegram" in text and "mailto:support@malayonlineclasses.in" in text
        assert "Draft" not in text and "Draft" not in str(resolve("/legal/terms", locale)["body"])
        contact = resolve("/contact", locale)
        assert contact["fallback"] is False and "Malay Dixit" in str(contact["body"])
        footer = Client().get("/api/v1/cms/site/", {"locale": locale}).json()["footer"]
        links = [link for column in footer["columns"] for link in column["links"]]
        assert [link["label"] for link in links if link["href"] == "/contact"] == [label]

    page = LegalPage.objects.get(slug="privacy", locale__language_code="en")
    page.body = plain_body(["Staff wrote this"])
    page.save_revision().publish()
    call_command("seed_cms")  # the same version: staff's words stay
    assert "Staff wrote this" in str(resolve("/legal/privacy")["body"])


def test_the_shared_account_line_reaches_a_site_on_version_1_0():
    """Slice 026g (FR-014, Q3): the 1.0 texts are replaced once by 1.1 with the approved line."""
    call_command("seed_cms")
    for page in LegalPage.objects.all():
        page.version = "1.0"
        page.save_revision().publish()
    call_command("seed_cms")
    lines = {
        "en": "One account works on all Malay Online Classes sites.",
        "hi": "एक खाता मलय ऑनलाइन क्लासेस की सभी साइटों पर चलता है।",
    }
    for locale, line in lines.items():
        for slug in ("terms", "privacy"):
            page = resolve(f"/legal/{slug}", locale)
            assert page["legal"]["version"] == "1.1"
            assert line in str(page["body"])


def test_force_resets_an_edited_home(django_user_model):
    call_command("seed_cms")
    home = HomePage.objects.get(locale__language_code="en")
    home.body = []
    home.save_revision(user=django_user_model.objects.create(email="owner@example.com")).publish()
    call_command("seed_cms")
    assert resolve("/")["body"] == []
    call_command("seed_cms", "--force")
    assert resolve("/")["body"][0]["type"] == "hero"


def test_seed_creates_the_donate_page_in_both_languages():
    from cms.tests.test_blocks import check_against_schema
    from donations.models import DonatePage

    call_command("seed_cms")
    call_command("seed_cms")
    assert DonatePage.objects.count() == 2
    en = resolve("/donate")
    assert en["page_type"] == "donate"
    types = [b["type"] for b in en["body"]]
    assert types == [
        "rich_text",
        "goal_progress",
        "upi_donation",
        "timeline",
        "supporters_wall",
        "faq",
    ]
    goal = en["body"][1]["value"]["goals"][0]
    assert goal["current_paise"] == 0  # honest placeholder: nothing claimed as raised
    statuses = [item["status"] for item in en["body"][3]["value"]["items"]]
    assert {"done", "in_progress", "planned"} <= set(statuses)
    card = next(b for b in en["body"] if b["type"] == "upi_donation")
    check_against_schema(card["value"], "UpiDonationBlock")
    hi = resolve("/donate", "hi")
    assert hi["fallback"] is False and hi["title"] == "हमारे लक्ष्य और सहयोग"
    assert next(b for b in hi["body"] if b["type"] == "upi_donation")["value"]["heading"] == (
        "UPI से दान करें"
    )


def test_force_resets_the_donate_page():
    from donations.models import DonatePage

    call_command("seed_cms")
    page = DonatePage.objects.get(locale__language_code="en")
    page.body = []
    page.save_revision().publish()
    call_command("seed_cms", "--force")
    assert any(b["type"] == "upi_donation" for b in resolve("/donate")["body"])


def test_seed_creates_about_in_both_languages_and_links_it_in_the_footer():
    call_command("seed_cms")
    call_command("seed_cms")
    en, hi = resolve("/about"), resolve("/about", "hi")
    assert en["page_type"] == "standard" and en["title"] == "About us"
    assert [b["type"] for b in en["body"]] == ["rich_text", "instructor_spotlight", "cta_banner"]
    assert hi["fallback"] is False and hi["title"] == "हमारे बारे में"
    assert "logo_strip" not in [b["type"] for b in en["body"]]  # never invented partners
    footer = Client().get("/api/v1/cms/site/", {"locale": "hi"}).json()["footer"]
    hrefs = [link["href"] for column in footer["columns"] for link in column["links"]]
    assert "/about" in hrefs and "/donate" in hrefs


@pytest.mark.parametrize("language", ["en", "hi"])
def test_home_has_the_shreeji_tutorials_band(language):
    """016 FR-001, FR-004: the band follows the featured courses and carries the owner's facts."""
    from courses.models import Instructor
    from institute import content
    from institute.models import InstitutePage

    call_command("seed_cms")
    home = HomePage.objects.get(locale__language_code=language)
    raw = list(home.body.raw_data)
    assert [block["type"] for block in raw] == HOME_ORDER
    band = raw[BAND]
    assert {block["value"]["options"]["theme"] for block in band} == {"accent"}
    assert [block["value"]["options"]["spacing"] for block in band] == ["sm", "none", "none", "sm"]

    texts = content.BAND[language]
    heading, stats, people, cta = (block["value"] for block in band)
    assert (heading["eyebrow"], heading["title"]) == (texts["eyebrow"], texts["title"])
    assert [(i["value"], i["suffix"], i["label"]) for i in stats["items"]] == texts["stats"]
    teachers = Instructor.objects.filter(locale__language_code="en", pk__in=people["instructors"])
    assert people["source"] == "chosen" and len(people["instructors"]) == 2
    assert [teachers.get(pk=pk).name for pk in people["instructors"]] == [
        "Padmja Dixit",
        "Malay Dixit",
    ]
    assert cta["title"] == texts["batches"]

    institute = InstitutePage.objects.get(locale__language_code="en")
    see, whatsapp = (button["link"] for button in cta["buttons"])
    assert (see["label"], see["page"], see["whatsapp"]) == (texts["see"], institute.pk, False)
    assert (whatsapp["label"], whatsapp["whatsapp"], whatsapp["page"]) == (
        texts["whatsapp"],
        True,
        None,
    )
    secondary = raw[0]["value"]["secondary_cta"]["link"]
    assert secondary["page"] == institute.pk and not secondary["url"]
    assert "feature_grid" not in [block["type"] for block in raw]  # 016 research R10


def test_band_links_in_the_api_while_the_institute_page_is_not_live():
    """The WhatsApp button stays; links to an unpublished /institute page are omitted (016 R1).

    Slice 017's setup publishes the page, so it is unpublished here first.
    """
    from institute.models import InstitutePage

    call_command("seed_cms")
    for language in ("en", "hi"):
        body = resolve("/", language)["body"]
        assert len(body[BAND][-1]["value"]["buttons"]) == 2
        assert body[0]["value"]["secondary_cta"]["link"]["href"] == "/institute"
    InstitutePage.objects.get(locale__language_code="en").unpublish()
    for language in ("en", "hi"):
        body = resolve("/", language)["body"]
        cta = body[BAND][-1]["value"]
        assert [button["link"]["label"] for button in cta["buttons"]] == [
            "WhatsApp us" if language == "en" else "WhatsApp पर संदेश भेजें"
        ]
        href = cta["buttons"][0]["link"]["href"]
        assert href.startswith("https://wa.me/919468739118?text=")
        assert cta["buttons"][0]["link"]["external"] is True
        assert body[0]["value"]["secondary_cta"] is None
        assert [person["name"] for person in body[BAND][2]["value"]["instructors"]] == [
            "Padmja Dixit",
            "Malay Dixit",
        ]
        assert all(person["photo"] is None for person in body[BAND][2]["value"]["instructors"])


def test_seed_publishes_the_institute_page_once_and_keeps_the_partner_record():
    from institute.models import InstitutePage, PartnerInstitute

    call_command("seed_cms")
    call_command("seed_cms", "--force")
    pages = InstitutePage.objects.all()
    assert {page.locale.language_code for page in pages} == {"en", "hi"}
    assert all(page.live for page in pages)
    assert PartnerInstitute.objects.count() == 2
