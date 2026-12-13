"""Shreeji Tutorials' own centre (slice 026c US2, contracts/api.md): one institute at most, marked
by the owner."""

from __future__ import annotations

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from rest_framework.test import APIClient

from setu import services
from setu.models import Institute, Record, Role

from .conftest import make, make_owner, open_institute

pytestmark = pytest.mark.django_db

CENTRE = "/api/v1/setu/centre/"


def _two() -> tuple[Institute, Institute]:
    first = open_institute((make("Asha Head"), [Role.HEAD.value]), name="Asha Classes")
    second = open_institute((make("Ravi Head"), [Role.HEAD.value]), name="Ravi Coaching")
    return first, second


def test_marking_moves_the_mark_and_records_both_sides() -> None:
    owner = make_owner()
    first, second = _two()
    services.mark_brand_centre(first, owner)
    services.mark_brand_centre(second, owner)
    assert list(Institute.objects.filter(brand_centre=True)) == [second]
    actions = list(Record.objects.order_by("pk").values_list("institute__slug", "action"))
    assert (first.slug, Record.Action.BRAND_CENTRE_SET) in actions
    assert (first.slug, Record.Action.BRAND_CENTRE_CLEARED) in actions
    assert (second.slug, Record.Action.BRAND_CENTRE_SET) in actions


def test_marking_twice_records_once() -> None:
    owner = make_owner()
    first, _ = _two()
    services.mark_brand_centre(first, owner)
    services.mark_brand_centre(first, owner)
    assert Record.objects.filter(action=Record.Action.BRAND_CENTRE_SET).count() == 1


def test_clearing_leaves_none() -> None:
    owner = make_owner()
    first, _ = _two()
    services.mark_brand_centre(first, owner)
    services.clear_brand_centre(owner)
    assert not Institute.objects.filter(brand_centre=True).exists()
    assert Record.objects.filter(action=Record.Action.BRAND_CENTRE_CLEARED).count() == 1


def test_the_database_holds_one_mark_at_most() -> None:
    first, second = _two()
    Institute.objects.filter(pk=first.pk).update(brand_centre=True)
    with pytest.raises(IntegrityError), transaction.atomic():
        Institute.objects.filter(pk=second.pk).update(brand_centre=True)


def test_only_an_open_institute_can_be_the_centre() -> None:
    owner = make_owner()
    first, _ = _two()
    services.pause(first, owner, "Closed for the holidays")
    with pytest.raises(services.Refused) as refused:
        services.mark_brand_centre(first, owner)
    assert refused.value.code == "not_open"


def test_the_command_marks_and_clears() -> None:
    make_owner()
    first, _ = _two()
    call_command("setu_brand_centre", first.slug)
    assert Institute.objects.get(brand_centre=True) == first
    call_command("setu_brand_centre", "--clear")
    assert not Institute.objects.filter(brand_centre=True).exists()
    with pytest.raises(CommandError):
        call_command("setu_brand_centre", "no-such-place")


def test_the_public_answer() -> None:
    owner = make_owner()
    first, _ = _two()
    client = APIClient()
    assert client.get(CENTRE).status_code == 404
    services.mark_brand_centre(first, owner)
    answer = client.get(CENTRE)
    assert answer.status_code == 200
    assert answer.json() == {"slug": first.slug, "name": "Asha Classes", "registration_open": True}
    services.pause(first, owner, "Closed for the holidays")
    assert client.get(CENTRE).status_code == 404
