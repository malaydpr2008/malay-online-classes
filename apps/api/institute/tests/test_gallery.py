"""Slice 017 research R4, FR-016 to FR-019: the gallery's data comes from the live gallery page."""

from unittest import mock

import pytest
from django.utils import translation

from cms.blocks.institute_gallery import InstituteGalleryBlock
from cms.tests.factories import OPTIONS, build_site
from courses.tests.factories import make_image
from institute.gallery import gallery_payload
from institute.models import InstituteGalleryPage, InstitutePage

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _no_revalidation():
    with mock.patch("cms.revalidate.schedule"):
        yield


def photo(title: str, program: str | None = None) -> dict:
    value = {
        "image": {"image": make_image(800, 600).pk, "alt": title, "decorative": False},
        "caption": title,
        "shows_students": False,
        "guardian_consent": False,
    }
    if program is not None:
        value["program"] = program
    return value


def film(
    url: str = "https://www.youtube.com/watch?v=aqz-KE-bpKQ", provider: str = "youtube"
) -> dict:
    return {
        "provider": provider,
        "video": None,
        "url": url if provider == "youtube" else "",
        "title": "A film",
        "caption": "",
        "poster": {"image": None, "alt": "", "decorative": False},
        "options": OPTIONS,
    }


def make_gallery(live: bool = True, **streams) -> InstituteGalleryPage:
    home = build_site()["home"]
    institute = InstitutePage(title="Shreeji Tutorials", slug="institute")
    home.add_child(instance=institute)
    institute.save_revision().publish()
    gallery = InstituteGalleryPage(title="Gallery", slug="gallery", live=False, **streams)
    institute.add_child(instance=gallery)
    if live:
        gallery.save_revision().publish()
    return gallery


def kinds(payload: dict) -> list[tuple[str, int]]:
    return [(c["kind"], len(c["items"])) for c in payload["collections"]]


def test_nothing_without_a_live_gallery_page():
    make_gallery(live=False, photos=[{"type": "photo", "value": photo("Classroom")}])
    assert gallery_payload("en", 6) == {"collections": [], "programs": [], "gallery_href": None}


def test_order_count_and_the_link_to_the_full_gallery():
    make_gallery(
        films=[{"type": "film", "value": film()}],
        student_work=[{"type": "work", "value": photo(f"Work {i}", "art")} for i in range(5)],
        photos=[{"type": "photo", "value": photo(f"Photo {i}")} for i in range(4)],
    )
    shown = gallery_payload("en", 3)
    assert kinds(shown) == [("photos", 3), ("work", 3), ("films", 1)]
    assert shown["gallery_href"] == "/institute/gallery"
    full = gallery_payload("en", None)
    assert kinds(full) == [("photos", 4), ("work", 5), ("films", 1)]
    assert full["gallery_href"] is None  # the gallery page itself


def test_programs_need_two_and_are_counted_in_program_order():
    make_gallery(
        student_work=[
            {"type": "work", "value": photo("Walk cycle", "animation")},
            {"type": "work", "value": photo("Still life", "art")},
            {"type": "work", "value": photo("Portrait", "art")},
            {"type": "work", "value": photo("Untitled")},
        ]
    )
    with translation.override("hi"):
        payload = gallery_payload("hi", None)
    assert payload["programs"] == [
        {"key": "art", "label": "स्केचिंग, पेंटिंग और रंग सिद्धांत", "count": 2},
        {"key": "animation", "label": "बेसिक एनिमेशन", "count": 1},
    ]
    work = payload["collections"][0]["items"]
    assert [item["program"] for item in work] == ["animation", "art", "art", None]


def test_one_program_gives_no_filter():
    make_gallery(student_work=[{"type": "work", "value": photo(f"W{i}", "art")} for i in range(3)])
    assert gallery_payload("en", None)["programs"] == []


def test_films_that_cannot_play_are_left_out():
    make_gallery(
        films=[
            {"type": "film", "value": film()},
            # a library film whose video was never chosen or isn't ready plays nothing
            {"type": "film", "value": film(provider="library")},
        ]
    )
    films = gallery_payload("en", None)["collections"]
    assert kinds({"collections": films}) == [("films", 1)]
    assert films[0]["items"][0]["video_id"] == "aqz-KE-bpKQ"


def test_hindi_falls_back_to_the_english_page_while_its_translation_is_a_draft():
    make_gallery(photos=[{"type": "photo", "value": photo("Classroom")}])
    assert kinds(gallery_payload("hi", 6)) == [("photos", 1)]


def test_the_block_value_carries_the_payload_and_never_the_consent_flags():
    make_gallery(
        photos=[
            {
                "type": "photo",
                "value": {**photo("Prize day"), "shows_students": True, "guardian_consent": True},
            }
        ]
    )
    block = InstituteGalleryBlock()
    with translation.override("en"):
        value = block.get_api_representation(
            block.to_python({"heading": "", "count": 6, "options": OPTIONS})
        )
    item = value["collections"][0]["items"][0]
    assert set(item) == {"image", "caption"}
    assert value["gallery_href"] == "/institute/gallery"
