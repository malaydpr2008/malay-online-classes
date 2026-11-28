"""Slice 016 SC-005: a partner record change reaches the website like the other site chrome."""

from unittest import mock

import pytest
from wagtail.models import Locale

from institute.models import PartnerInstitute

pytestmark = pytest.mark.django_db


@pytest.fixture
def schedule():
    with mock.patch("cms.revalidate.schedule") as patched:
        yield patched


def test_save_and_delete_schedule_a_revalidation(schedule):
    record = PartnerInstitute.objects.create(
        locale=Locale.objects.get(language_code="en"), name="Shreeji Tutorials"
    )
    assert schedule.call_count >= 1
    schedule.reset_mock()
    record.address = "Dungarpur"
    record.save()
    assert schedule.call_count >= 1
    schedule.reset_mock()
    record.delete()
    assert schedule.call_count >= 1
