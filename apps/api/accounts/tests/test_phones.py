"""Phones typed the way people type them (slice 019 research R3, spec FR-005)."""

import pytest
from django.core.exceptions import ValidationError

from accounts.models import e164_validator
from accounts.phones import normalize


@pytest.mark.parametrize(
    ("typed", "stored"),
    [
        ("9876543210", "+919876543210"),
        ("098765 43210", "+919876543210"),
        ("0 98765 43210", "+919876543210"),
        ("+91 98765-43210", "+919876543210"),
        ("91 9876543210", "+919876543210"),
        ("919876543210", "+919876543210"),
        ("+91-98765.43210", "+919876543210"),
        ("0091 98765 43210", "+919876543210"),
        ("(+44) 20 7946 0958", "+442079460958"),
        ("+1 415 555 0100", "+14155550100"),
        ("  6123456789 ", "+916123456789"),
    ],
)
def test_common_ways_of_writing_a_number_become_e164(typed, stored):
    assert normalize(typed) == stored
    e164_validator(normalize(typed))  # the model's own check accepts it


@pytest.mark.parametrize("typed", ["12345", "5876543210", "abc", "+0123456789", "+91 98765"])
def test_numbers_that_cannot_be_phones_are_refused_by_the_model_check(typed):
    with pytest.raises(ValidationError):
        e164_validator(normalize(typed))


@pytest.mark.parametrize("typed", ["", "   ", None])
def test_empty_stays_empty(typed):
    assert normalize(typed) == ""
