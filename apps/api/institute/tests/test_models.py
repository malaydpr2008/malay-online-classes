"""Slice 016 data-model: the partner institute record."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from wagtail.models import Locale
from wagtail_localize.fields import SynchronizedField, get_translatable_fields

from institute.models import WHATSAPP_MESSAGE_DEFAULT, PartnerInstitute

pytestmark = pytest.mark.django_db


def make(**fields) -> PartnerInstitute:
    values = {"name": "Shreeji Tutorials", "locale": Locale.objects.get(language_code="en")}
    return PartnerInstitute(**{**values, **fields})


def errors_of(record: PartnerInstitute) -> dict[str, list[str]]:
    with pytest.raises(ValidationError) as caught:
        record.full_clean()
    return caught.value.message_dict


def test_a_minimal_record_is_valid_with_the_default_message():
    record = make()
    record.full_clean()
    assert record.whatsapp_message == WHATSAPP_MESSAGE_DEFAULT
    assert record.open_days == []


def test_name_is_required():
    assert "name" in errors_of(make(name=""))


@pytest.mark.parametrize("number", ["+919468739118", "94687 39118", "1234567", "9" * 16])
def test_whatsapp_must_be_digits_with_country_code(number):
    message = "Digits only, with country code (e.g. 919876543210)."
    assert message in errors_of(make(whatsapp=number))["whatsapp"]


def test_closing_time_must_follow_opening_time():
    record = make(opens_at=datetime.time(20), closes_at=datetime.time(10))
    assert errors_of(record)["closes_at"] == ["The closing time must be after the opening time."]
    make(opens_at=datetime.time(10), closes_at=datetime.time(20)).full_clean()
    make(opens_at=datetime.time(10)).full_clean()  # one time alone is allowed (hours then hide)


def test_open_days_are_iso_weekdays_and_unique():
    assert errors_of(make(open_days=[1, 1]))["open_days"] == ["Choose each day only once."]
    assert "open_days" in errors_of(make(open_days=[0]))
    assert "open_days" in errors_of(make(open_days=[8]))
    make(open_days=[1, 2, 3, 4, 5, 6]).full_clean()


def test_one_record_per_language():
    make().save()
    make(name="Hindi", locale=Locale.objects.get(language_code="hi")).save()
    with pytest.raises(IntegrityError), transaction.atomic():
        make(name="Second").save()


def test_contact_and_hours_are_synchronised_and_text_is_translated():
    fields = {field.field_name: field for field in get_translatable_fields(PartnerInstitute)}
    for name in ("whatsapp", "phone", "opens_at", "closes_at", "open_days"):
        assert isinstance(fields[name], SynchronizedField), name
    for name in ("name", "address", "whatsapp_message"):
        assert not isinstance(fields[name], SynchronizedField), name
        assert fields[name].is_translated(PartnerInstitute()), name


def test_label_is_the_name_and_language():
    assert str(make()).startswith("Shreeji Tutorials (")
