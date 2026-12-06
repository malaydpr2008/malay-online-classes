"""Slice 017 contracts/institute-composition.md: the default `/institute` body (SC-006)."""

from typing import Any

import pytest
from django.utils import translation

from cms.blocks import PageBodyBlock
from cms.tests.test_blocks import check_against_schema
from institute import content

pytestmark = pytest.mark.django_db

ORDER = [
    "hero", "stats", "instructor_spotlight", "heading", "feature_grid", "feature_grid",
    "testimonials", "institute_gallery", "cta_banner", "faq", "contact_map",
]  # fmt: skip

# Every text the default page may show, taken from the contract (docs/07 facts only). A new claim
# (a fee, an age, a timing, a result) must be added on purpose, with the owner's fact behind it.
ALLOWED_EN = {
    "Our partner institute", "Shreeji Tutorials",
    "English, art, animation and game development, taught in person in Dungarpur, Rajasthan. "
    "New batches from April 2027.",
    "WhatsApp us", "Call", "years of teaching", "students taught", "results so far", "Our teachers",
    "Programs", "Classes start from April 2027. Ask us on WhatsApp for timings and fees.",
    "English", "School English",
    "Padmja Dixit · Class 9 to 12 · English compulsory and English literature", "College English",
    "Padmja Dixit · College students · English compulsory and English literature",
    "Ask on WhatsApp", "Art, Animation and Game Development",
    "Sketching, painting and colour theory", "Malay Dixit", "Basic animation", "Game development",
    "Malay Dixit · The full pipeline, from idea to a playable game",
    "What students and parents say", "Gallery", "New batches from April 2027",
    "Message us to ask about a place in a batch.", "Questions parents ask",
    "Where is Shreeji Tutorials?",
    "<p>BM70, Brahmsthali, New Colony, Dungarpur, Rajasthan. “Get directions” below opens it in "
    "Maps.</p>",
    "What do you teach?",
    "<p>English compulsory and English literature for Class 9 to 12 and college, with Padmja "
    "Dixit; sketching, painting, colour theory, basic animation and game development, with Malay "
    "Dixit.</p>",
    "When do new batches start?", "<p>From April 2027.</p>",
    "How do I ask about timings and fees?",
    "<p>Message us on WhatsApp or call +91 94687 39118.</p>",
    "Are the classes online?",
    "<p>No, classes are in person in Dungarpur. The free online courses are on this website.</p>",
}  # fmt: skip
NUMBERS = {25, 1000, 100}


def texts(value: Any) -> set[str]:
    """Every non-empty string a visitor could read (labels, titles, bodies), skipping settings."""
    skip = {"type", "variant", "source", "style", "align", "level", "heading_level", "columns",
            "icon", "theme", "spacing", "width", "anchor_id", "visible_on", "url", "alt",
            "prefix", "size", "card_style"}  # fmt: skip
    found: set[str] = set()
    if isinstance(value, dict):
        for key, item in value.items():
            if key not in skip:
                found |= texts(item)
    elif isinstance(value, list):
        for item in value:
            found |= texts(item)
    elif isinstance(value, str) and value and value not in ("+", "%"):
        found.add(value)
    return found


def numbers(value: Any) -> set[int]:
    if isinstance(value, dict):
        return set().union(*(numbers(v) for k, v in value.items() if k != "instructors"), set())
    if isinstance(value, list):
        return set().union(*(numbers(v) for v in value), set())
    return {value} if isinstance(value, int) and not isinstance(value, bool) else set()


@pytest.mark.parametrize("language", ["en", "hi"])
def test_order_and_kinds_follow_docs_05(language):
    body = content.institute_body(language, [1, 2])
    assert [block["type"] for block in body] == ORDER
    PageBodyBlock().to_python(body)  # valid StreamField data


@pytest.mark.parametrize("language", ["en", "hi"])
def test_every_contact_link_comes_from_the_partner_record(language):
    body = content.institute_body(language, [1, 2])
    hero = body[0]["value"]
    assert hero["primary_cta"]["link"]["whatsapp"] and hero["secondary_cta"]["link"]["call"]
    grids = [block["value"] for block in body if block["type"] == "feature_grid"]
    assert [grid["heading_level"] for grid in grids] == ["h3", "h3"]  # groups under "Programs"
    links = [item["link"] for grid in grids for item in grid["items"]]
    assert len(links) == 5 and all(link["whatsapp"] and not link["url"] for link in links)
    banner = body[ORDER.index("cta_banner")]["value"]
    assert [button["link"]["whatsapp"] for button in banner["buttons"]] == [True]
    assert body[-1]["value"]["show_directions"] and body[-1]["value"]["show_hours"]


def test_english_texts_are_only_owner_facts():
    body = content.institute_body("en", [1, 2])
    assert texts(body) <= ALLOWED_EN, texts(body) - ALLOWED_EN
    assert numbers(body) - {6} <= NUMBERS  # 6 = how many testimonials/gallery items to show


def test_hindi_has_the_same_shape_and_says_the_same_numbers():
    english, hindi = content.institute_body("en", [1, 2]), content.institute_body("hi", [1, 2])
    assert numbers(english) == numbers(hindi)
    assert [block["type"] for block in english] == [block["type"] for block in hindi]
    # names stay in English letters in both languages (owner, 2026-12-04)
    same_in_both = {"WhatsApp us", "Shreeji Tutorials", "Malay Dixit", "Padmja Dixit"}
    assert not texts(hindi) & (ALLOWED_EN - same_in_both)


def test_no_images_testimonials_or_donations_in_the_default():
    body = content.institute_body("en", [1, 2])
    assert all(block["type"] not in ("upi_donation", "goal_progress", "supporters_wall")
               for block in body)  # fmt: skip
    testimonials = body[ORDER.index("testimonials")]["value"]
    assert testimonials["source"] == "manual" and testimonials["items"] == []
    assert body[0]["value"]["image"]["image"] is None


def test_the_api_value_of_every_block_matches_its_schema():
    names = {"hero": "HeroBlock", "stats": "StatsBlock", "heading": "HeadingBlock",
             "instructor_spotlight": "InstructorSpotlightBlock", "feature_grid": "FeatureGridBlock",
             "testimonials": "TestimonialsBlock",
             "institute_gallery": "InstituteGalleryBlock", "cta_banner": "CtaBannerBlock",
             "faq": "FaqBlock", "contact_map": "ContactMapBlock"}  # fmt: skip
    stream = PageBodyBlock()
    with translation.override("en"):
        for block in stream.get_api_representation(
            stream.to_python(content.institute_body("en", []))
        ):
            check_against_schema(block["value"], names[block["type"]])
