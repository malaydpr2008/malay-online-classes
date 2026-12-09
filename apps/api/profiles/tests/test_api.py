"""Slice 019 US2: the starting questions and `GET/PUT /api/v1/me/profile/`.

Contract: specs/019-member-profiles/contracts/me-profile.md.
"""

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from rest_framework.test import APIClient
from wagtail.models import Locale

from courses.tests.factories import subject
from profiles.models import ProfileAnswer, ProfileChoice, ProfileQuestion

User = get_user_model()
pytestmark = pytest.mark.django_db
URL = "/api/v1/me/profile/"
STARTING = ["city", "state", "i-am", "class", "school", "subjects", "want-to-learn", "heard-from"]


@pytest.fixture
def member():
    return User.objects.create_user(email="m@x.com", password="Strong-pass-2026", full_name="Meera")


@pytest.fixture
def client(member):
    c = APIClient()
    c.force_authenticate(member)
    return c


def put(client, answers, lang="en"):
    return client.put(f"{URL}?lang={lang}", {"answers": answers}, format="json")


# ── the starting questions (FR-012, research R8) ─────────────────────────────────────────


def test_the_starting_questions_exist_in_order_with_both_languages():
    found = list(ProfileQuestion.objects.values_list("key", flat=True))
    assert found == STARTING
    for question in ProfileQuestion.objects.all():
        assert question.label_en and question.label_hi, question.key
        for choice in question.choices.all():
            assert choice.label_en and choice.label_hi, (question.key, choice.key)
    states = ProfileQuestion.objects.get(key="state").choices.values_list("key", flat=True)
    assert len(states) == 37 and "rajasthan" in states and "outside-india" in states
    classes = ProfileQuestion.objects.get(key="class")
    assert classes.shown_if.key == "student" and classes.shown_if.question.key == "i-am"
    assert classes.choices.count() == 16


def test_the_starting_questions_migration_changes_nothing_when_run_again():
    from importlib import import_module

    from django.apps import apps

    migration = import_module("profiles.migrations.0002_starting_questions")
    ProfileQuestion.objects.filter(key="city").update(label_en="Town (changed by an Admin)")
    before = ProfileChoice.objects.count()
    migration.create_questions(apps, None)
    assert ProfileQuestion.objects.count() == len(STARTING)
    assert ProfileChoice.objects.count() == before
    assert ProfileQuestion.objects.get(key="city").label_en == "Town (changed by an Admin)"


def test_one_answer_per_member_and_question(member):
    city = ProfileQuestion.objects.get(key="city")
    ProfileAnswer.objects.create(user=member, question=city, text="Dungarpur")
    with pytest.raises(IntegrityError):
        ProfileAnswer.objects.create(user=member, question=city, text="Udaipur")


def test_a_question_with_answers_cannot_be_deleted_only_archived(member):
    from django.db.models import ProtectedError

    city = ProfileQuestion.objects.get(key="city")
    ProfileAnswer.objects.create(user=member, question=city, text="Dungarpur")
    with pytest.raises(ProtectedError):
        city.delete()


# ── GET (FR-009, FR-011, FR-013) ─────────────────────────────────────────────────────────


def test_visitors_are_refused():
    assert APIClient().get(URL).status_code in (401, 403)


def test_get_lists_questions_in_order_with_english_wording(client):
    body = client.get(f"{URL}?lang=en").json()
    assert [q["key"] for q in body["questions"]] == STARTING
    i_am = next(q for q in body["questions"] if q["key"] == "i-am")
    assert i_am["label"] == "I am a" and i_am["kind"] == "choice" and i_am["max_length"] is None
    assert i_am["choices"][0] == {"key": "student", "label": "Student"}
    city = next(q for q in body["questions"] if q["key"] == "city")
    assert (
        city["max_length"] == 80
        and city["choices"] == []
        and city["hint"] == "For example: Dungarpur"
    )
    klass = next(q for q in body["questions"] if q["key"] == "class")
    assert klass["shown_if"] == {"question": "i-am", "choice": "student"}
    assert body["answers"] == {}


def test_get_in_hindi_falls_back_to_english_where_hindi_is_blank(client):
    ProfileQuestion.objects.filter(key="school").update(label_hi="")
    body = client.get(f"{URL}?lang=hi").json()
    labels = {q["key"]: q["label"] for q in body["questions"]}
    assert labels["i-am"] == "मैं हूँ"
    assert labels["school"] == "School / college / institute"


def test_archived_questions_and_choices_are_not_offered(client):
    ProfileQuestion.objects.filter(key="heard-from").update(archived=True)
    ProfileChoice.objects.filter(question__key="i-am", key="other").update(archived=True)
    body = client.get(URL).json()
    keys = [q["key"] for q in body["questions"]]
    assert "heard-from" not in keys
    i_am = next(q for q in body["questions"] if q["key"] == "i-am")
    assert "other" not in [c["key"] for c in i_am["choices"]]


def test_subjects_are_offered_once_per_subject_in_the_readers_language(client):
    maths = subject("Mathematics", "mathematics")
    hindi, _ = Locale.objects.get_or_create(language_code="hi")
    hindi_maths = maths.copy_for_translation(hindi)
    hindi_maths.name = "गणित"
    hindi_maths.save()
    subject("Science", "science")
    subject("Old", "old", is_archived=True)
    en = next(q for q in client.get(f"{URL}?lang=en").json()["questions"] if q["key"] == "subjects")
    hi = next(q for q in client.get(f"{URL}?lang=hi").json()["questions"] if q["key"] == "subjects")
    assert [c["label"] for c in en["choices"]] == ["Mathematics", "Science"]
    assert [c["label"] for c in hi["choices"]] == [
        "गणित",
        "Science",
    ]  # Science has no Hindi: English
    assert en["choices"][0]["key"] == hi["choices"][0]["key"] == str(maths.translation_key)


def test_get_reads_in_a_fixed_number_of_queries(client, django_assert_max_num_queries):
    put(client, {"city": "Dungarpur", "i-am": ["student"], "class": ["class-10"]})
    with django_assert_max_num_queries(8):
        client.get(URL)


# ── PUT (FR-010, FR-011, data-model validation) ──────────────────────────────────────────


def test_put_saves_any_subset_and_get_returns_it(client, member):
    response = put(client, {"city": "  Dungarpur  ", "i-am": ["student"], "class": ["class-10"]})
    assert response.status_code == 200, response.json()
    assert response.json()["answers"] == {
        "city": "Dungarpur",
        "i-am": ["student"],
        "class": ["class-10"],
    }
    assert client.get(URL).json()["answers"]["city"] == "Dungarpur"
    assert ProfileAnswer.objects.filter(user=member).count() == 3


def test_put_changes_only_the_keys_sent_and_clears_with_empty_values(client, member):
    put(client, {"city": "Dungarpur", "school": "Shreeji Tutorials", "heard-from": ["youtube"]})
    put(client, {"city": None, "school": "", "heard-from": []})
    assert client.get(URL).json()["answers"] == {}
    assert not ProfileAnswer.objects.filter(user=member).exists()
    put(client, {"city": "Udaipur"})
    put(client, {"school": "Shreeji Tutorials"})
    assert client.get(URL).json()["answers"] == {"city": "Udaipur", "school": "Shreeji Tutorials"}


def test_a_hidden_answer_is_kept_when_the_condition_changes(client, member):
    put(client, {"i-am": ["student"], "class": ["class-10"]})
    put(client, {"i-am": ["parent"]})
    assert ProfileAnswer.objects.filter(user=member, question__key="class").exists()
    assert client.get(URL).json()["answers"]["class"] == [
        "class-10"
    ]  # the form hides it, nothing is lost


def test_several_choices_and_subjects(client):
    maths = subject("Mathematics", "mathematics")
    science = subject("Science", "science")
    keys = [str(maths.translation_key), str(science.translation_key)]
    assert put(client, {"subjects": keys}).status_code == 200
    assert client.get(URL).json()["answers"]["subjects"] == keys


@pytest.mark.parametrize(
    ("answers", "key"),
    [
        ({"nope": "x"}, "nope"),
        ({"i-am": ["student", "parent"]}, "i-am"),
        ({"i-am": ["astronaut"]}, "i-am"),
        ({"state": [1]}, "state"),
        ({"city": "x" * 81}, "city"),
        ({"city": ["Dungarpur"]}, "city"),
        ({"subjects": ["not-a-subject"]}, "subjects"),
    ],
)
def test_put_refuses_and_saves_nothing(client, member, answers, key):
    response = put(client, {**answers, "school": "Kept out"})
    assert response.status_code == 400
    assert key in response.json()["answers"]
    assert not ProfileAnswer.objects.filter(user=member).exists()


def test_archived_questions_and_choices_cannot_be_answered(client):
    ProfileQuestion.objects.filter(key="heard-from").update(archived=True)
    ProfileChoice.objects.filter(question__key="i-am", key="other").update(archived=True)
    assert put(client, {"heard-from": ["youtube"]}).status_code == 400
    assert put(client, {"i-am": ["other"]}).status_code == 400


def test_put_is_throttled_like_other_account_writes():
    from accounts.views import AccountWriteThrottle
    from profiles.api import ProfileView

    view = ProfileView()
    view.request = type("R", (), {"method": "PUT"})()
    assert any(isinstance(throttle, AccountWriteThrottle) for throttle in view.get_throttles())
