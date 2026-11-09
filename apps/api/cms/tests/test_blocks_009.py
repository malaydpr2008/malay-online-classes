"""Slice 009 blocks: #24 UPI card, #25 goals, #9 instructors, #30 logos (contracts/blocks.md)."""

import pytest
from django.utils import translation
from wagtail.blocks import StructBlockValidationError
from wagtail.models import Locale

from cms.blocks import LessonBodyBlock, PageBodyBlock
from cms.blocks.goal_progress import GoalProgressBlock
from cms.blocks.instructor_spotlight import InstructorSpotlightBlock
from cms.blocks.logo_strip import LogoStripBlock
from cms.blocks.upi_donation import UpiDonationBlock
from cms.models import SiteSettings
from courses.tests.factories import instructor, make_image

from .factories import OPTIONS
from .test_blocks import check_against_schema

pytestmark = pytest.mark.django_db


def api(block, raw):
    return block.get_api_representation(block.to_python(raw))


def card(**extra):
    return {"variant": "full", "heading": "Support free learning", "appeal": "Every rupee helps.",
            "amounts": [100, 500], "options": OPTIONS, **extra}  # fmt: skip


def set_upi(vpa="malay@okaxis", prefill=False):
    settings = SiteSettings.load()
    settings.upi_vpa = vpa
    settings.upi_prefill_amounts = prefill
    settings.save()


def test_card_is_a_page_block_not_a_lesson_block():
    assert "upi_donation" in PageBodyBlock.base_blocks
    assert "upi_donation" not in LessonBodyBlock.base_blocks


def test_without_a_upi_id_the_payload_is_null_and_amounts_are_hints():
    data = api(UpiDonationBlock(), card())
    check_against_schema(data, "UpiDonationBlock")
    assert data["upi"] is None
    assert data["amounts"] == [{"rupees": 100, "link": None}, {"rupees": 500, "link": None}]
    assert data["donate_href"] == "/donate" and data["tell_us_href"] == "/donate/tell-us"


def test_with_a_upi_id_the_card_carries_the_site_payload():
    set_upi()
    data = api(UpiDonationBlock(), card())
    check_against_schema(data, "UpiDonationBlock")
    assert data["upi"]["vpa"] == "malay@okaxis"
    assert data["upi"]["link"].startswith("upi://pay?pa=malay@okaxis&")
    assert all(option["link"] is None for option in data["amounts"])


def test_prefill_on_turns_amounts_into_links():
    set_upi(prefill=True)
    data = api(UpiDonationBlock(), card(amounts=[500]))
    assert data["amounts"][0]["link"] == data["upi"]["link"] + "&am=500.00"
    assert "am=" not in data["upi"]["qr_text"]


def test_amount_limits():
    block = UpiDonationBlock()
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python(card(amounts=[0])))
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python(card(amounts=[1, 2, 3, 4, 5, 6, 7])))
    block.clean(block.to_python(card(variant="compact", amounts=[])))


# ── #25 Impact / goal progress ───────────────────────────────────────────────────────────────


def goals(*pairs, heading="Our goals"):
    items = [
        {"title": f"Goal {n}", "description": "", "target": target, "current": current}
        for n, (target, current) in enumerate(pairs)
    ]
    return {"heading": heading, "options": OPTIONS, "goals": items}


def test_goal_percent_paise_and_reached():
    data = api(GoalProgressBlock(), goals((50000, 0), (50000, 12500), (40000, 50000)))
    check_against_schema(data, "GoalProgressBlock")
    first, quarter, over = data["goals"]
    assert (first["percent"], first["reached"]) == (0, False)
    assert quarter == {"title": "Goal 1", "description": "", "target_paise": 5000000,
                       "current_paise": 1250000, "percent": 25, "reached": False}  # fmt: skip
    assert (over["percent"], over["reached"]) == (125, True)


def test_goal_percent_rounds_down():
    assert api(GoalProgressBlock(), goals((3, 2)))["goals"][0]["percent"] == 66


def test_goal_target_must_be_positive_and_count_limited():
    block = GoalProgressBlock()
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python(goals((0, 0))))
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python(goals((1, 0), (1, 0), (1, 0), (1, 0), (1, 0))))


# ── #9 Instructor spotlight ──────────────────────────────────────────────────────────────────


def spotlight(**extra):
    return {"variant": "grid", "heading": "Our teachers", "source": "all", "instructors": [],
            "options": OPTIONS, **extra}  # fmt: skip


def test_all_instructors_in_sort_order_without_private_fields():
    asha, ravi = instructor("Asha Verma"), instructor("Ravi Kumar")
    ravi.sort_order = 1
    ravi.save()
    data = api(InstructorSpotlightBlock(), spotlight())
    check_against_schema(data, "InstructorSpotlightBlock")
    assert [person["name"] for person in data["instructors"]] == ["Ravi Kumar", "Asha Verma"]
    assert set(data["instructors"][0]) == {"name", "title", "bio", "photo"}  # never `user`
    assert asha.pk  # created


def test_chosen_keeps_order_skips_missing_and_single_shows_one():
    asha, ravi = instructor("Asha Verma"), instructor("Ravi Kumar")
    block = InstructorSpotlightBlock()
    data = api(block, spotlight(source="chosen", instructors=[ravi.pk, asha.pk]))
    assert [person["name"] for person in data["instructors"]] == ["Ravi Kumar", "Asha Verma"]
    ravi_pk = ravi.pk
    ravi.delete()
    data = api(block, spotlight(source="chosen", instructors=[ravi_pk, asha.pk]))
    assert [person["name"] for person in data["instructors"]] == ["Asha Verma"]
    single = api(block, spotlight(variant="single"))
    assert len(single["instructors"]) == 1


def test_hindi_page_uses_the_hindi_translation():
    asha = instructor("Asha Verma")
    hindi = asha.copy_for_translation(Locale.objects.get(language_code="hi"))
    hindi.title = "गणित की शिक्षिका"
    hindi.bio = "गणित पढ़ाती हैं।"
    hindi.save()
    with translation.override("hi"):
        data = api(InstructorSpotlightBlock(), spotlight())
    assert data["instructors"][0]["title"] == "गणित की शिक्षिका"
    assert data["instructors"][0]["bio"] == "गणित पढ़ाती हैं।"


# ── #30 Logo / partner strip ─────────────────────────────────────────────────────────────────


def logos(*items, heading="Our supporters"):
    return {"heading": heading, "options": OPTIONS, "logos": list(items)}


def logo(image, alt="Partner", url=""):
    return {"image": image.pk, "alt": alt, "url": url}


def test_logos_carry_alt_url_and_small_renditions():
    image = make_image(640, 256)
    data = api(LogoStripBlock(), logos(logo(image, "Acme", "https://acme.example"), logo(image)))
    check_against_schema(data, "LogoStripBlock")
    first = data["logos"][0]
    assert first["alt"] == "Acme" and first["url"] == "https://acme.example"
    assert first["image"]["alt"] == "Acme" and first["image"]["width"] <= 320


def test_logo_alt_is_required_and_count_limited():
    image = make_image(640, 256)
    block = LogoStripBlock()
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python(logos(logo(image, "  "), logo(image))))
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python(logos(logo(image))))
    block.clean(block.to_python(logos(logo(image), logo(image))))
