"""Slice 009 US4: the supporters wall (FR-013, FR-018, FR-019, SC-006)."""

from datetime import UTC, datetime
from unittest import mock

import pytest
from django.contrib.auth import get_user_model

from cms.blocks.supporters_wall import SupportersWallBlock
from cms.tests.factories import OPTIONS
from cms.tests.test_blocks import check_against_schema
from donations import selectors, services
from donations.models import DonationIntent

pytestmark = pytest.mark.django_db


@pytest.fixture
def admin():
    return get_user_model().objects.create_user(email="admin@example.com", password="x")


def report(**fields):
    values = {"name": "Asha", "message": "Thanks", "show_on_wall": True, "amount_paise": 50000}
    return DonationIntent.objects.create(**{**values, **fields})


def test_only_opted_in_named_and_approved_reports_show(admin):
    shown = report(name="Shown")
    report(name="Waiting")
    report(name="Private", show_on_wall=False)
    unnamed = report(name="")
    services.approve_for_wall(shown.pk, admin)
    # an unnamed report can't be approved, and a direct write is still filtered out
    DonationIntent.objects.filter(pk=unnamed.pk).update(wall_approved_at=datetime.now(UTC))
    assert [entry["name"] for entry in selectors.wall(24)] == ["Shown"]


def test_newest_approval_first_with_a_limit_and_an_ist_month(admin):
    first, second = report(name="First"), report(name="Second")
    services.approve_for_wall(first.pk, admin)
    services.approve_for_wall(second.pk, admin)
    DonationIntent.objects.filter(pk=first.pk).update(
        wall_approved_at=datetime(2026, 10, 31, 20, 0, tzinfo=UTC)  # 1 Nov in India
    )
    entries = selectors.wall(24)
    assert [entry["name"] for entry in entries] == ["Second", "First"]
    assert entries[1]["month"] == "2026-11"
    assert len(selectors.wall(1)) == 1


def test_the_wall_never_carries_amounts_ids_or_review_data(admin):
    services.approve_for_wall(report().pk, admin)
    for entry in selectors.wall(24):
        assert set(entry) == {"name", "message", "month"}
    data = SupportersWallBlock().get_api_representation(
        SupportersWallBlock().to_python({"heading": "Thank you", "limit": 6, "options": OPTIONS})
    )
    check_against_schema(data, "SupportersWallBlock")
    assert "50000" not in str(data) and "500" not in str(data["entries"])


def test_limit_bounds():
    block = SupportersWallBlock()
    with pytest.raises(Exception):  # noqa: B017 - wagtail raises a StructBlockValidationError
        block.clean(block.to_python({"heading": "", "limit": 5, "options": OPTIONS}))
    block.clean(block.to_python({"heading": "", "limit": 60, "options": OPTIONS}))


def test_the_site_refreshes_only_when_the_wall_changes(admin):
    with mock.patch("donations.signals.revalidate.schedule") as schedule:
        intent = report()  # a new report waits for review
        assert schedule.call_count == 0
        services.verify(intent.pk, admin)  # not a wall change
        assert schedule.call_count == 0
        services.approve_for_wall(intent.pk, admin)
        assert schedule.call_count == 1
        services.remove_from_wall(intent.pk, admin)
        assert schedule.call_count == 2
        services.approve_for_wall(intent.pk, admin)
        DonationIntent.objects.get(pk=intent.pk).delete()
        assert schedule.call_count == 4
        report(name="Other").delete()  # never on the wall
        assert schedule.call_count == 4
