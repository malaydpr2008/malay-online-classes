"""Slice 017 research R2/R3: "Call" and "Get directions" come from the partner record only."""

from urllib.parse import quote

import pytest
from django.core.exceptions import ValidationError
from wagtail.models import Locale

from institute.api import directions_href, institute_payload, tel_href
from institute.models import MAP_LINK_MESSAGE, PartnerInstitute

pytestmark = pytest.mark.django_db

ADDRESS = "BM70, Brahmsthali, New Colony, Dungarpur, Rajasthan"


def record(**fields) -> PartnerInstitute:
    values = {
        "locale": Locale.objects.get(language_code="en"),
        "name": "Shreeji Tutorials",
        "address": ADDRESS,
    }
    return PartnerInstitute.objects.create(**{**values, **fields})


@pytest.mark.parametrize(
    ("phone", "href"),
    [("+91 94687 39118", "tel:+919468739118"), ("919468739118", "tel:+919468739118"), ("", None)],
)
def test_tel_href_is_digits_with_a_plus(phone, href):
    assert tel_href(record(phone=phone)) == href


def test_directions_search_the_address_without_a_map_link():
    assert directions_href(record()) == (
        "https://www.google.com/maps/search/?api=1&query=" + quote(ADDRESS, safe="")
    )


def test_directions_collapse_whitespace_and_encode_hindi():
    hindi = "बीएम70,  न्यू कॉलोनी\nडूंगरपुर"
    href = directions_href(record(address=hindi))
    assert href is not None
    query = href.split("query=", 1)[1]
    assert query.isascii()
    assert query == quote("बीएम70, न्यू कॉलोनी डूंगरपुर", safe="")


def test_a_map_link_wins_over_the_address():
    link = "https://maps.app.goo.gl/AbCdEf123"
    assert directions_href(record(map_link=link)) == link


def test_no_directions_without_link_or_address():
    assert directions_href(record(address="")) is None
    assert directions_href(None) is None
    assert tel_href(None) is None


@pytest.mark.parametrize(
    "link",
    [
        "https://maps.app.goo.gl/AbCdEf123",
        "https://goo.gl/maps/AbCdEf123",
        "https://www.google.com/maps/place/Dungarpur",
        "https://google.com/maps/@23.84,73.71,15z",
        "https://maps.google.com/?q=23.84,73.71",
    ],
)
def test_google_maps_links_are_accepted(link):
    PartnerInstitute(
        name="x", map_link=link, locale=Locale.objects.get(language_code="en")
    ).full_clean()


@pytest.mark.parametrize(
    "link",
    [
        "http://maps.app.goo.gl/AbCdEf123",
        "https://example.com/maps/place",
        "https://www.google.com/search?q=dungarpur",
        "https://goo.gl/AbCdEf",
        "https://maps.app.goo.gl.evil.example/x",
        "javascript:alert(1)",
    ],
)
def test_other_links_are_refused(link):
    with pytest.raises(ValidationError) as caught:
        PartnerInstitute(
            name="x", map_link=link, locale=Locale.objects.get(language_code="en")
        ).full_clean()
    assert MAP_LINK_MESSAGE in caught.value.message_dict["map_link"]


def test_map_link_and_phone_are_shared_with_the_hindi_record():
    english = record(phone="+91 94687 39118", map_link="https://maps.app.goo.gl/AbCdEf123")
    hindi = english.copy_for_translation(Locale.objects.get(language_code="hi"))
    hindi.name = "श्रीजी ट्यूटोरियल्स"
    hindi.save()
    data = institute_payload("hi")
    assert data is not None
    assert data["directions_href"] == "https://maps.app.goo.gl/AbCdEf123"
    assert data["tel_href"] == "tel:+919468739118"
