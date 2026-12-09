"""Slice 019 US3: profile filters, the phone column, the CSV and the Learner page's profile.

Contract: specs/019-member-profiles/contracts/workspace.md.
"""

from __future__ import annotations

import csv
import io
from typing import Any

import pytest
from django.contrib.auth import get_user_model

from accounts import roles
from accounts.models import AuthEvent
from courses.tests.factories import site
from profiles.models import ProfileQuestion
from profiles.services import save_answers

from .test_workspace_pages import LEARNERS, client_for, html

pytestmark = pytest.mark.django_db
User = get_user_model()


def member(name: str, phone: str = "", **answers: Any) -> Any:
    user = User.objects.create_user(
        email=f"{name.lower()}@example.com",
        password="x-Pass-12345",
        full_name=name,
        phone=phone,
    )
    # `klass` stands for the "class" question (a Python keyword)
    given = {
        key.replace("_", "-").replace("klass", "class"): value for key, value in answers.items()
    }
    assert save_answers(user, given) == {}
    return user


@pytest.fixture
def people():
    site()
    return {
        "asha": member(
            "Asha",
            "+919800000001",
            i_am=["student"],
            klass=["class-10"],
            state=["rajasthan"],
            city="Dungarpur",
        ),
        "bhavya": member("Bhavya", i_am=["student"], klass=["class-10"], state=["gujarat"]),
        "chirag": member(
            "Chirag",
            "+919800000003",
            i_am=["student"],
            klass=["class-12"],
            state=["rajasthan"],
        ),
        # a class answer kept from when he was a Student: hidden, so it counts as missing
        "dev": member("Dev", "+919800000004", i_am=["student"], klass=["class-10"]),
        "esha": member("Esha"),
    }


@pytest.fixture
def admin():
    return client_for(roles.ADMIN)


def names(page: str) -> set[str]:
    return {name for name in ("Asha", "Bhavya", "Chirag", "Dev", "Esha") if f">{name}</a>" in page}


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("phone=given", {"Asha", "Chirag", "Dev"}),
        ("phone=missing", {"Bhavya", "Esha"}),
        ("a_state=rajasthan", {"Asha", "Chirag"}),
        ("a_i-am=student&a_class=class-10", {"Asha", "Bhavya", "Dev"}),
        ("a_i-am=student&a_class=class-10&a_state=rajasthan&phone=given", {"Asha"}),
        ("a_city=given", {"Asha"}),
        ("a_city=missing", {"Bhavya", "Chirag", "Dev", "Esha"}),
        ("t_city=dungar", {"Asha"}),
        ("a_nope=given", {"Asha", "Bhavya", "Chirag", "Dev", "Esha"}),  # unknown: ignored
    ],
)
def test_each_filter_alone_and_combined(people, admin, query, expected):
    page = html(admin, f"{LEARNERS}?{query}")
    assert names(page) == expected
    assert 'data-testid="learners-count"' in page  # the matching count (staff accounts included)


def test_a_hidden_answer_counts_as_missing(people, admin):
    assert save_answers(people["dev"], {"i-am": ["parent"]}) == {}
    assert names(html(admin, f"{LEARNERS}?a_class=class-10")) == {"Asha", "Bhavya"}
    assert "Dev" in names(html(admin, f"{LEARNERS}?a_class=missing"))


def test_archived_questions_are_not_offered_as_filters(people, admin):
    ProfileQuestion.objects.filter(key="heard-from").update(archived=True)
    page = html(admin, LEARNERS)
    assert 'name="a_state"' in page and 'name="t_city"' in page
    assert 'name="a_heard-from"' not in page
    assert "+919800000001" in page  # the phone column


def read_csv(response) -> list[list[str]]:
    body = b"".join(response.streaming_content).decode()
    return list(csv.reader(io.StringIO(body)))


def test_the_csv_holds_the_filtered_rows_in_english_words(people, admin):
    ProfileQuestion.objects.filter(key="heard-from").update(archived=True)
    response = admin.get(f"{LEARNERS}?a_state=rajasthan&export=csv")
    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/csv")
    rows = read_csv(response)
    header = rows[0]
    assert header[:6] == ["Name", "Email", "Phone", "Joined", "Last sign-in", "Roles"]
    assert "How did you hear about us?" in header  # archived questions keep their column
    by_name = {row[0]: dict(zip(header, row, strict=True)) for row in rows[1:]}
    assert set(by_name) == {"Asha", "Chirag"}
    assert by_name["Asha"]["Phone"] == "+919800000001"
    assert by_name["Asha"]["State"] == "Rajasthan"
    assert by_name["Asha"]["I am a"] == "Student"
    assert by_name["Asha"]["Class / course / exam"] == "Class 10"
    assert by_name["Asha"]["City / town"] == "Dungarpur"
    event = AuthEvent.objects.get(event=AuthEvent.Event.REPORT_EXPORTED)
    assert event.detail == {"report": "learners", "filters": "a_state=rajasthan"}


def test_several_choices_are_joined(people, admin):
    from courses.tests.factories import subject

    maths, science = subject("Mathematics", "mathematics"), subject("Science", "science")
    keys = [str(maths.translation_key), str(science.translation_key)]
    assert save_answers(people["esha"], {"subjects": keys}) == {}
    rows = read_csv(admin.get(f"{LEARNERS}?a_subjects=given&export=csv"))
    header = rows[0]
    assert dict(zip(header, rows[1], strict=True))["Subjects you like"] == "Mathematics; Science"


def test_the_learner_page_shows_phone_bio_and_answers(people, admin):
    asha = people["asha"]
    asha.bio = "I like algebra."
    asha.save()
    ProfileQuestion.objects.filter(key="city").update(archived=True)
    page = html(admin, f"{LEARNERS}{asha.pk}/")
    assert "+919800000001" in page and "I like algebra." in page
    assert 'data-testid="learner-profile"' in page
    assert "Rajasthan" in page and "Class 10" in page
    assert "Dungarpur" in page and "(archived question)" in page
    assert AuthEvent.objects.filter(event=AuthEvent.Event.LEARNER_VIEWED, target=asha).exists()


def test_an_empty_profile_says_so(people, admin):
    page = html(admin, f"{LEARNERS}{people['esha'].pk}/")
    assert 'data-testid="learner-profile-empty"' in page


@pytest.mark.parametrize("role", [roles.CONTENT_EDITOR, roles.REVIEWER, roles.WRITER])
def test_other_staff_are_refused(people, role):
    client = client_for(role)
    for url in (LEARNERS, f"{LEARNERS}?export=csv", f"{LEARNERS}{people['asha'].pk}/"):
        assert client.get(url).status_code in (302, 403)
    assert not AuthEvent.objects.filter(event=AuthEvent.Event.REPORT_EXPORTED).exists()


def test_a_page_of_50_reads_in_bounded_queries(admin, django_assert_max_num_queries):
    site()
    for index in range(60):
        member(f"Bulk{index}", i_am=["student"], state=["rajasthan"])
    with django_assert_max_num_queries(40):
        html(admin, f"{LEARNERS}?a_i-am=student&a_state=rajasthan&phone=missing")
