"""Slice 016 US2: an Admin keeps the partner institute's contact in Settings.

Research R2; roles per docs/04 (site chrome is Admin only).
"""

import datetime

import pytest
from wagtail.models import Locale

from accounts import roles
from cms.tests.factories import staff_client
from institute.models import PartnerInstitute

pytestmark = pytest.mark.django_db

LIST = "/cms-admin/snippets/institute/partnerinstitute/"


@pytest.fixture
def record() -> PartnerInstitute:
    return PartnerInstitute.objects.create(
        locale=Locale.objects.get(language_code="en"),
        name="Shreeji Tutorials",
        whatsapp="919468739118",
        opens_at=datetime.time(10),
        closes_at=datetime.time(20),
    )


def form_data(**overrides) -> dict[str, object]:
    data: dict[str, object] = {
        "name": "Shreeji Tutorials",
        "address": "BM70, Brahmsthali, New Colony, Dungarpur, Rajasthan",
        "whatsapp": "919468739118",
        "phone": "",
        "opens_at": "10:00",
        "closes_at": "20:00",
        "open_days": ["1", "2", "3", "4", "5", "6"],
        "whatsapp_message": "Hello",
    }
    return {**data, **overrides}


def test_admin_edits_the_record_with_day_checkboxes(record):
    client = staff_client("admin@example.com", roles.ADMIN)
    page = client.get(f"{LIST}edit/{record.pk}/")
    assert page.status_code == 200
    html = page.content.decode()
    assert 'type="checkbox" name="open_days"' in html
    for heading in ("Institute", "Contact", "Opening hours", "WhatsApp message"):
        assert heading in html

    response = client.post(f"{LIST}edit/{record.pk}/", form_data(open_days=["6", "1", "3"]))
    assert response.status_code == 302, response.content.decode()[:2000]
    record.refresh_from_db()
    assert record.open_days == [1, 3, 6]
    assert record.address.startswith("BM70")


def test_admin_sees_validation_messages(record):
    client = staff_client("admin@example.com", roles.ADMIN)
    response = client.post(
        f"{LIST}edit/{record.pk}/", form_data(whatsapp="+91 94687", closes_at="09:00")
    )
    assert response.status_code == 200
    html = response.content.decode()
    assert "Digits only, with country code" in html
    assert "The closing time must be after the opening time." in html


def test_partner_institute_is_in_the_settings_menu(record):
    client = staff_client("admin@example.com", roles.ADMIN)
    html = client.get("/cms-admin/").content.decode()
    assert "Partner institute" in html and LIST in html


@pytest.mark.parametrize("role", [roles.CONTENT_EDITOR, roles.REVIEWER])
def test_editors_and_reviewers_cannot_edit_it(record, role):
    client = staff_client(f"{role.replace(' ', '').lower()}@example.com", role)
    assert client.get(f"{LIST}edit/{record.pk}/").status_code in (302, 403)
    response = client.post(f"{LIST}edit/{record.pk}/", form_data(name="Changed"))
    assert response.status_code in (302, 403)
    record.refresh_from_db()
    assert record.name == "Shreeji Tutorials"
