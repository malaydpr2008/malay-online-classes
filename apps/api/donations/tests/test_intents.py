"""Slice 009 US3: POST /api/v1/donations/intents/ (contracts/donations-api.md, FR-015, FR-016)."""

import pytest
from django.contrib.auth import get_user_model
from django.middleware.csrf import _get_new_csrf_string
from rest_framework.test import APIClient

from cms.models import SiteSettings
from donations.models import DonationIntent

pytestmark = pytest.mark.django_db
URL = "/api/v1/donations/intents/"


def post(client, body, **extra):
    return client.post(URL, body, format="json", **extra)


def test_saves_every_field_and_says_thanks(anon):
    response = post(anon, {
        "amount": "500", "name": "  Asha  ", "message": "Thank you!", "show_on_wall": True,
        "utm_source": "whatsapp", "utm_medium": "share", "utm_campaign": "donate", "website": "",
    })  # fmt: skip
    assert response.status_code == 201
    assert response.json() == {"ok": True}
    intent = DonationIntent.objects.get()
    assert intent.amount_paise == 50000
    assert (intent.name, intent.message, intent.show_on_wall) == ("Asha", "Thank you!", True)
    assert (intent.utm_source, intent.utm_medium, intent.utm_campaign) == (
        "whatsapp",
        "share",
        "donate",
    )
    assert (
        intent.flagged is False and intent.verified_at is None and intent.wall_approved_at is None
    )


def test_everything_is_optional(anon):
    assert post(anon, {}).status_code == 201
    intent = DonationIntent.objects.get()
    assert intent.amount_paise is None and intent.name == "" and intent.show_on_wall is False


@pytest.mark.parametrize(
    ("amount", "paise"), [("1", 100), ("99.5", 9950), (250.75, 25075), ("1000000", 100_000_000)]
)
def test_amounts_in_rupees_become_paise(anon, amount, paise):
    assert post(anon, {"amount": amount}).status_code == 201
    assert DonationIntent.objects.get().amount_paise == paise


@pytest.mark.parametrize("amount", ["0", "-5", "10.555", "1000000.01", "abc", "0.5"])
def test_bad_amounts_are_field_errors(anon, amount):
    response = post(anon, {"amount": amount})
    assert response.status_code == 400
    body = response.json()
    assert body["code"] == "invalid" and "amount" in body["fields"]
    assert not DonationIntent.objects.exists()


def test_text_limits_and_control_characters(anon):
    assert post(anon, {"name": "x" * 61}).status_code == 400
    assert post(anon, {"message": "x" * 281}).status_code == 400
    assert post(anon, {"name": "Bad\u0000"}).status_code == 400  # DRF refuses NUL characters
    assert post(anon, {"name": "Asha\u0007", "message": "Hi\u200bthere"}).status_code == 201
    intent = DonationIntent.objects.get()
    assert intent.name == "Asha" and intent.message == "Hithere"


def test_bot_trap_saves_nothing(anon):
    response = post(anon, {"name": "Bot", "website": "http://spam.example"})
    assert response.status_code == 400
    assert response.json() == {"code": "rejected"}
    assert not DonationIntent.objects.exists()


def test_reports_are_throttled(anon):
    for _ in range(5):
        assert post(anon, {}).status_code == 201
    assert post(anon, {}).status_code == 429
    assert DonationIntent.objects.count() == 5


@pytest.mark.parametrize(
    ("name", "message"),
    [("Asha", "see www.spam.example"), ("Asha", "visit https://x.example"), ("spam.com", "")],
)
def test_links_are_flagged(anon, name, message):
    post(anon, {"name": name, "message": message})
    assert DonationIntent.objects.get().flagged is True


def test_blocked_words_are_flagged(anon):
    settings = SiteSettings.load()
    settings.blocked_words = "badword"
    settings.save()
    post(anon, {"message": "a badword here"})
    post(anon, {"message": "all good"})
    assert [i.flagged for i in DonationIntent.objects.order_by("pk")] == [True, False]


def test_signed_in_learners_can_report_too_and_are_not_linked():
    user = get_user_model().objects.create_user(email="learner@example.com", password="x")
    client = APIClient(enforce_csrf_checks=True)
    client.force_login(user)
    assert post(client, {"name": "No token"}).status_code == 403
    token = _get_new_csrf_string()
    client.cookies["csrftoken"] = token
    assert post(client, {"name": "Learner"}, HTTP_X_CSRFTOKEN=token).status_code == 201
    assert DonationIntent.objects.count() == 1


def test_no_personal_data_is_stored():
    fields = {field.name for field in DonationIntent._meta.get_fields()}
    assert fields == {
        "id", "created_at", "updated_at", "amount_paise", "name", "message", "show_on_wall",
        "utm_source", "utm_medium", "utm_campaign", "flagged", "verified_at", "verified_by",
        "wall_approved_at", "wall_approved_by",
    }  # fmt: skip
