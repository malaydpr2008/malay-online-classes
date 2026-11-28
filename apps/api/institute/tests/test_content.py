"""Slice 016 research R9: the owner's facts, shared by `seed_cms` and `setup_site`."""

import datetime

import pytest

from cms.tests.factories import build_site
from courses.models import Instructor
from institute import content
from institute.models import InstitutePage, PartnerInstitute

pytestmark = pytest.mark.django_db


@pytest.fixture
def site():
    return build_site()


def test_partner_record_in_both_languages_and_idempotent(site):
    first = content.ensure_partner()
    again = content.ensure_partner()
    assert again.pk == first.pk
    assert PartnerInstitute.objects.count() == 2
    assert first.name == "Shreeji Tutorials"
    assert first.address == "BM70, Brahmsthali, New Colony, Dungarpur, Rajasthan"
    assert first.whatsapp == "919468739118"
    assert (first.opens_at, first.closes_at) == (datetime.time(10), datetime.time(20))
    assert first.open_days == []  # days to confirm
    hindi = PartnerInstitute.objects.get(locale__language_code="hi")
    assert hindi.translation_key == first.translation_key
    assert hindi.name == "श्रीजी ट्यूटोरियल्स"
    assert hindi.whatsapp == first.whatsapp and hindi.opens_at == first.opens_at


def test_partner_edits_are_kept(site):
    record = content.ensure_partner()
    record.address = "Edited by an Admin"
    record.save()
    assert content.ensure_partner().address == "Edited by an Admin"


def test_two_teachers_without_photos_and_idempotent(site):
    people = content.ensure_teachers()
    assert [person.name for person in people] == ["Padmja Dixit", "Malay Dixit"]
    assert [person.pk for person in content.ensure_teachers()] == [p.pk for p in people]
    assert Instructor.objects.filter(locale__language_code="en").count() == 2
    assert not Instructor.objects.filter(photo__isnull=False).exists()
    hindi = Instructor.objects.get(locale__language_code="hi", name="Padmja Dixit")
    assert hindi.title == "अंग्रेज़ी · कक्षा 9 से 12 और कॉलेज"


def test_institute_page_is_an_english_draft_and_stays_one(site):
    page = content.ensure_institute_page()
    assert page.slug == "institute" and page.title == "Shreeji Tutorials"
    assert not page.live and page.get_parent().specific == site["home"]
    page.title = "Edited"
    page.save_revision()
    again = content.ensure_institute_page()
    again.refresh_from_db()
    assert again.pk == page.pk and not again.live
    assert InstitutePage.objects.count() == 1  # English only


def test_band_texts_match_in_both_languages():
    en, hi = content.BAND["en"], content.BAND["hi"]
    assert set(en) == set(hi)
    assert [value for value, _suffix, _label in en["stats"]] == [25, 1000, 100]
    assert [suffix for _value, suffix, _label in hi["stats"]] == ["", "+", "%"]
