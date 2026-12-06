"""Block library: each block's API value has the documented shape (contracts/blocks.md)."""

from typing import Any

import pytest
from django.core.management import call_command
from django.test import Client

from cms.blocks import PageBodyBlock
from cms.schema import page_body_components

pytestmark = pytest.mark.django_db


def seeded_body(locale: str = "en") -> list[dict[str, Any]]:
    call_command("seed_cms")
    response = Client().get("/api/v1/cms/pages/resolve/", {"path": "/", "locale": locale})
    return response.json()["body"]


def check_against_schema(value: dict[str, Any], component: str) -> None:
    """Every documented property is present (and nothing else) — the web relies on it."""
    schema = page_body_components()[component]
    assert set(value) == set(schema["properties"]), component


def test_seeded_home_blocks_match_their_schema():
    names = {
        "hero": "HeroBlock",
        "stats": "StatsBlock",
        "continue_learning": "ContinueLearningBlock",
        "course_carousel": "CourseCarouselBlock",
        "article_list": "ArticleListBlock",
        "heading": "HeadingBlock",
        "instructor_spotlight": "InstructorSpotlightBlock",
        "path_showcase": "PathShowcaseBlock",
        "testimonials": "TestimonialsBlock",
        "qa_highlights": "QaHighlightsBlock",
        "upi_donation": "UpiDonationBlock",
        "cta_banner": "CtaBannerBlock",
        "faq": "FaqBlock",
    }
    for block in seeded_body():
        check_against_schema(block["value"], names[block["type"]])
        assert set(block["value"]["options"]) == {
            "theme",
            "spacing",
            "width",
            "anchor_id",
            "visible_on",
        }
        assert block["id"]


def test_home_block_values():
    body = seeded_body()
    hero = body[0]["value"]
    # the seed publishes /institute (slice 017), so the hero links to it
    assert body[0]["type"] == "hero"
    assert hero["secondary_cta"]["link"]["href"] == "/institute"
    assert hero["primary_cta"]["link"] == {"label": "Browse free courses", "href": "/courses",
                                           "external": False}  # fmt: skip
    assert [s["value"] for s in body[1]["value"]["items"]] == [100, 2, 0, 24]
    assert body[4]["type"] == "article_list"  # slice 018
    assert [s["value"] for s in body[6]["value"]["items"]] == [25, 1000, 100]
    buttons = body[8]["value"]["buttons"]
    assert [(b["style"], b["size"], b["icon"]) for b in buttons] == [
        ("solid", "lg", "arrow-right"),
        ("outline", "lg", None),
    ]
    assert buttons[0]["link"]["href"] == "/institute"
    assert buttons[1]["link"]["href"].startswith("https://wa.me/919468739118?text=")
    faq = body[-1]["value"]
    assert faq["faq_schema"] is True and faq["items"][0]["answer"].startswith("<p>")


def test_rich_text_and_heading_shapes():
    block = PageBodyBlock()
    value = block.to_python(
        [
            {"type": "rich_text", "value": {"body": "<p>Hi <script>x</script></p>"}},
            {"type": "heading", "value": {"title": "Section", "level": "h3", "align": "center"}},
        ]
    )
    rich, heading = block.get_api_representation(value)
    assert rich["value"]["body"] == "<p>Hi </p>"
    check_against_schema(rich["value"], "RichTextBlock")
    assert heading["value"]["level"] == "h3" and heading["value"]["align"] == "center"
    assert heading["value"]["options"]["theme"] == "default"  # defaults fill missing options
    check_against_schema(heading["value"], "HeadingBlock")


# ── Library blocks (US4) ──────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("url", "video_id"),
    [
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://youtu.be/dQw4w9WgXcQ?t=10", "dQw4w9WgXcQ"),
        ("https://m.youtube.com/watch?v=dQw4w9WgXcQ&list=x", "dQw4w9WgXcQ"),
        ("https://www.youtube.com/embed/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://youtube.com/shorts/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://vimeo.com/123", None),
        ("https://www.youtube.com/watch?v=short", None),
    ],
)
def test_youtube_ids(url, video_id):
    from cms.blocks.video import youtube_id

    assert youtube_id(url) == video_id


def test_video_block_validates_and_exposes_the_id():
    from wagtail.blocks import StructBlockValidationError

    from cms.blocks.video import VideoBlock

    block = VideoBlock()
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python({"url": "https://vimeo.com/1", "title": "x"}))
    value = block.to_python({"url": "https://youtu.be/dQw4w9WgXcQ", "title": "Intro"})
    data = block.get_api_representation(value)
    assert data["video_id"] == "dQw4w9WgXcQ" and data["poster"] is None
    check_against_schema(data, "VideoBlock")


def test_testimonials_latest_and_manual_follow_the_language():
    from django.utils import translation
    from wagtail.models import Locale

    from cms.blocks.testimonials import TestimonialsBlock
    from cms.models import Testimonial

    en, hi = Locale.objects.get(language_code="en"), Locale.objects.get(language_code="hi")
    first = Testimonial.objects.create(locale=en, quote="Great notes", name="Asha", role="Student")
    Testimonial.objects.create(locale=en, quote="Clear videos", name="Ravi")
    hindi = first.copy_for_translation(hi)
    hindi.quote = "बढ़िया नोट्स"
    hindi.save()

    block = TestimonialsBlock()
    latest = block.to_python({"source": "latest", "count": 1, "variant": "single"})
    with translation.override("en"):
        data = block.get_api_representation(latest)
    assert [item["name"] for item in data["items"]] == ["Ravi"]  # newest first, count respected
    check_against_schema(data, "TestimonialsBlock")

    manual = block.to_python({"source": "manual", "items": [first.pk], "count": 6})
    with translation.override("hi"):
        assert block.get_api_representation(manual)["items"][0]["quote"] == "बढ़िया नोट्स"
        # "latest" in Hindi only has the one translated item
        assert (
            len(block.get_api_representation(block.to_python({"source": "latest"}))["items"]) == 1
        )


def test_columns_nest_simple_blocks():
    from cms.blocks.columns import ColumnsBlock

    block = ColumnsBlock()
    value = block.to_python(
        {
            "ratio": "1-1",
            "columns": [
                {"blocks": [{"type": "rich_text", "value": {"body": "<p>Left</p>"}}]},
                {"blocks": [{"type": "callout", "value": {"kind": "tip", "body": "<p>Right</p>"}}]},
            ],
        }
    )
    data = block.get_api_representation(value)
    assert data["columns"][0]["blocks"][0]["type"] == "rich_text"
    assert data["columns"][1]["blocks"][0]["value"]["kind"] == "tip"
    nested = page_body_components()["Column"]["properties"]["blocks"]["items"]["oneOf"]
    assert [item["properties"]["type"]["enum"][0] for item in nested] == [
        "rich_text", "heading", "callout", "quote", "video", "image_text",
        "figure", "code", "math", "table", "downloads",  # slice 003
        "button_row",  # slice 018a
    ]  # fmt: skip


def test_every_library_block_is_documented():
    components = page_body_components()
    for name in [
        "TestimonialsBlock", "TimelineBlock", "ImageTextBlock", "GalleryBlock", "VideoBlock",
        "QuoteBlock", "CalloutBlock", "AnnouncementBlock", "DividerBlock", "ColumnsBlock",
    ]:  # fmt: skip
        assert components[name]["properties"]["options"] == {
            "$ref": "#/components/schemas/CommonOptions"
        }
    assert components["CalloutBlock"]["properties"]["kind"]["enum"] == [
        "note", "tip", "warning", "important", "exam-tip",
    ]  # fmt: skip
