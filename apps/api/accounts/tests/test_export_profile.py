"""Slice 019 US5 (FR-020, FR-021): the export holds the bio, the profile answers and the prompts;
deleting the account removes them."""

from datetime import timedelta

import pytest
from django.utils import timezone

from accounts import privacy
from accounts.models import User
from profiles.models import ProfileAnswer, ProfileQuestion
from profiles.services import save_answers

pytestmark = pytest.mark.django_db


@pytest.fixture
def member() -> User:
    user = User.objects.create_user(
        email="me@x.com", password="Strong-pass-2026", full_name="Meera", phone="+919876543210"
    )
    user.bio = "I like algebra."
    user.phone_prompt_later_at = timezone.now()
    user.save()
    errors = save_answers(
        user,
        {
            "city": "Dungarpur",
            "i-am": ["student"],
            "class": ["class-10"],
            "heard-from": ["youtube"],
        },
    )
    assert errors == {}
    return user


def test_the_export_holds_bio_answers_and_prompts(member):
    ProfileQuestion.objects.filter(key="heard-from").update(archived=True)
    payload = privacy.export_payload(member)
    assert payload["format_version"] == 10
    assert payload["profile"]["phone"] == "+919876543210"
    assert payload["profile"]["bio"] == "I like algebra."
    details = {row["question_key"]: row for row in payload["profile_details"]}
    assert details["city"] == {
        "question": "City / town",
        "question_key": "city",
        "archived": False,
        "answer": "Dungarpur",
    }
    assert details["i-am"]["answer"] == "Student"  # English words, not keys
    assert details["class"]["answer"] == "Class 10"
    assert (
        details["heard-from"]["archived"] is True
    )  # archived questions are still the member's data
    assert details["heard-from"]["answer"] == "YouTube"
    assert payload["prompts"]["phone_later_at"] is not None
    assert payload["prompts"]["details_note_dismissed_at"] is None


def test_deletion_after_the_grace_period_removes_the_answers(member):
    member.is_active = False
    member.deletion_scheduled_for = timezone.now() - timedelta(minutes=1)
    member.save()
    assert ProfileAnswer.objects.filter(user=member).count() == 4
    assert privacy.purge_deleted_accounts() == 1
    assert not ProfileAnswer.objects.exists()
