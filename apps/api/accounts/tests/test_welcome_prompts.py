"""Slice 019 US1: the session's `ask_phone`, the phone typed the Indian way, and the prompts
(`POST /api/v1/me/prompts/`: "Later" is final, the details note stays dismissed)."""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.views import AccountWriteThrottle, PromptView

User = get_user_model()
pytestmark = pytest.mark.django_db
ME = "/api/v1/me/"
SESSION = "/api/v1/me/session/"
PROMPTS = "/api/v1/me/prompts/"


@pytest.fixture
def user():
    return User.objects.create_user(email="m@x.com", password="Strong-pass-2026", full_name="Meera")


@pytest.fixture
def client(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


def ask_phone(user) -> bool:
    c = Client()
    c.force_login(user)
    return c.get(SESSION).json()["user"]["ask_phone"]


# ── ask_phone (research R2) ─────────────────────────────────────────────────────────────


def test_a_new_member_without_a_phone_is_asked(user):
    assert ask_phone(user) is True


def test_an_older_account_without_a_phone_is_asked_too(user):
    # clarification 2026-12-09: accounts made before this slice get the same card
    User.objects.filter(pk=user.pk).update(date_joined=timezone.now() - timedelta(days=400))
    assert ask_phone(user) is True


def test_a_member_with_a_phone_is_not_asked(user):
    user.phone = "+919876543210"
    user.save()
    assert ask_phone(user) is False


def test_later_is_final_even_after_the_phone_is_removed(user):
    user.phone_prompt_later_at = timezone.now()
    user.save()
    assert ask_phone(user) is False


def test_removing_the_phone_asks_again_when_later_was_never_chosen(user):
    user.phone = "+919876543210"
    user.save()
    user.phone = ""
    user.save()
    assert ask_phone(user) is True


def test_visitors_get_no_user():
    assert Client().get(SESSION).json() == {"user": None}


# ── the phone typed the Indian way (FR-005) ───────────────────────────────────────────────


def test_patch_stores_an_indian_style_number_in_e164(client, user):
    response = client.patch(ME, {"phone": "098765 43210"}, format="json")
    assert response.status_code == 200, response.json()
    user.refresh_from_db()
    assert user.phone == "+919876543210"
    assert response.json()["phone"] == "+919876543210"


def test_patch_refuses_a_number_that_cannot_be_a_phone(client, user):
    response = client.patch(ME, {"phone": "12345"}, format="json")
    assert response.status_code == 400
    assert "phone" in response.json()
    user.refresh_from_db()
    assert user.phone == ""


def test_patch_can_clear_the_phone(client, user):
    user.phone = "+919876543210"
    user.save()
    response = client.patch(ME, {"phone": ""}, format="json")
    assert response.status_code == 200
    user.refresh_from_db()
    assert user.phone == ""


def test_patch_saves_the_bio_trimmed_and_refuses_over_160(client, user):
    assert client.patch(ME, {"bio": "  I teach maths.  "}, format="json").status_code == 200
    user.refresh_from_db()
    assert user.bio == "I teach maths."
    response = client.patch(ME, {"bio": "x" * 161}, format="json")
    assert response.status_code == 400 and "bio" in response.json()


# ── prompts (FR-006, FR-014) ─────────────────────────────────────────────────────────────


def test_later_is_recorded_once_and_ends_the_card(client, user):
    assert client.post(PROMPTS, {"prompt": "phone_later"}, format="json").status_code == 204
    user.refresh_from_db()
    first = user.phone_prompt_later_at
    assert first is not None
    assert client.post(PROMPTS, {"prompt": "phone_later"}, format="json").status_code == 204
    user.refresh_from_db()
    assert user.phone_prompt_later_at == first
    assert ask_phone(user) is False
    body = client.get(ME).json()
    assert body["phone_prompt_later"] is True and body["details_note_dismissed"] is False


def test_the_details_note_stays_dismissed(client, user):
    assert client.post(PROMPTS, {"prompt": "details_note"}, format="json").status_code == 204
    user.refresh_from_db()
    assert user.details_note_dismissed_at is not None
    assert user.phone_prompt_later_at is None
    assert client.get(ME).json()["details_note_dismissed"] is True


def test_unknown_prompts_are_refused(client):
    assert client.post(PROMPTS, {"prompt": "nope"}, format="json").status_code == 400
    assert client.post(PROMPTS, {}, format="json").status_code == 400


def test_visitors_cannot_answer_prompts():
    assert APIClient().post(PROMPTS, {"prompt": "phone_later"}, format="json").status_code in (
        401,
        403,
    )


def test_prompts_need_the_csrf_token(user):
    c = APIClient(enforce_csrf_checks=True)
    c.force_login(user)
    assert c.post(PROMPTS, {"prompt": "phone_later"}, format="json").status_code == 403


def test_prompts_are_throttled_like_other_account_writes():
    assert AccountWriteThrottle in PromptView.throttle_classes
