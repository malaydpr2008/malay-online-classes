"""Slice 009 US4: the Donations queue in /cms-admin/ (FR-017, contracts/permissions.md)."""

import pytest
from auditlog.models import LogEntry

from accounts import roles
from cms.tests.factories import staff_client
from donations.models import DonationIntent

pytestmark = pytest.mark.django_db

LIST = "/cms-admin/snippets/donations/donationintent/"
BULK = "/cms-admin/bulk/donations/donationintent/"


def report(**fields):
    values = {"name": "Asha", "message": "Thank you", "show_on_wall": True, "amount_paise": 50000}
    return DonationIntent.objects.create(**{**values, **fields})


@pytest.fixture
def admin_client():
    return staff_client("admin@example.com", roles.ADMIN)


def test_admin_lists_and_filters(admin_client):
    report(name="Waiting one")
    report(name="Linky", message="see www.spam.com", flagged=True)
    response = admin_client.get(LIST)
    assert response.status_code == 200
    page = response.content.decode()
    assert "Waiting one" in page and "₹500" in page and "Waiting for approval" in page
    flagged = admin_client.get(LIST, {"status": "flagged"}).content.decode()
    assert "Linky" in flagged and "Waiting one" not in flagged


def test_admin_cannot_add_reports(admin_client):
    assert admin_client.get(f"{LIST}add/").status_code in (302, 403)


def test_bulk_actions_verify_approve_and_remove(admin_client):
    shown, private = report(name="Shown"), report(name="Private", show_on_wall=False)
    ids = f"?id={shown.pk}&id={private.pk}&next={LIST}"
    assert admin_client.post(f"{BULK}verify/{ids}").status_code == 302
    assert admin_client.post(f"{BULK}approve_wall/{ids}").status_code == 302
    shown.refresh_from_db()
    private.refresh_from_db()
    assert shown.verified_at and private.verified_at
    assert shown.on_wall and not private.on_wall  # ineligible rows are skipped
    assert admin_client.post(f"{BULK}remove_wall/?id={shown.pk}&next={LIST}").status_code == 302
    shown.refresh_from_db()
    assert not shown.on_wall
    actors = {entry.actor.email for entry in LogEntry.objects.get_for_object(shown) if entry.actor}
    assert actors == {"admin@example.com"}


def test_edit_corrects_the_amount_in_rupees_but_not_the_donors_words(admin_client):
    intent = report()
    edit = f"{LIST}edit/{intent.pk}/"
    assert admin_client.get(edit).status_code == 200
    response = admin_client.post(edit, {"amount_rupees": "450.50", "name": "Changed"})
    assert response.status_code == 302
    intent.refresh_from_db()
    assert intent.amount_paise == 45050 and intent.name == "Asha"


@pytest.mark.parametrize("role", [roles.CONTENT_EDITOR, roles.REVIEWER])
def test_other_staff_cannot_see_or_act(role):
    intent = report()
    client = staff_client(f"{role.lower().replace(' ', '')}@example.com", role)
    assert client.get(LIST).status_code in (302, 403)
    assert client.get(f"{LIST}edit/{intent.pk}/").status_code in (302, 403)
    client.post(f"{BULK}approve_wall/?id={intent.pk}&next={LIST}")
    intent.refresh_from_db()
    assert intent.wall_approved_at is None
    assert "Donations" not in client.get("/cms-admin/").content.decode()


@pytest.mark.parametrize(
    ("paise", "text"),
    [
        (None, "—"),
        (50000, "₹500"),
        (45050, "₹450.50"),
        (100_000_000, "₹10,00,000"),
        (123456789, "₹12,34,567.89"),
    ],
)
def test_amounts_use_indian_grouping(paise, text):
    from donations.wagtail_hooks import rupees

    assert rupees(paise) == text


def test_admin_can_delete_a_report_and_it_is_logged(admin_client):
    intent = report(name="Spam")
    pk = intent.pk
    assert admin_client.post(f"{LIST}delete/{pk}/").status_code == 302
    assert not DonationIntent.objects.filter(pk=pk).exists()
    deletions = LogEntry.objects.filter(
        object_pk=str(pk), action=LogEntry.Action.DELETE, actor__email="admin@example.com"
    )
    assert deletions.exists()


def test_a_content_editor_cannot_delete():
    intent = report()
    client = staff_client("editor-del@example.com", roles.CONTENT_EDITOR)
    assert client.post(f"{LIST}delete/{intent.pk}/").status_code in (302, 403)
    assert DonationIntent.objects.filter(pk=intent.pk).exists()
