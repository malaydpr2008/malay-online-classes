"""The registration form (FR-003, FR-004; research R2, R11)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from setu import form

from .conftest import CHILD, api, inside, make, open_institute

pytestmark = pytest.mark.django_db


def wrong(institute, *, agreed=True, **typed):
    with pytest.raises(form.Wrong) as error:
        form.read(institute, {**CHILD, **typed}, agreed=agreed)
    return error.value.errors


def test_a_filled_in_form():
    found = form.read(open_institute(), {**CHILD, "unknown": "x"}, agreed=True)
    assert (found.name, found.born, found.phone) == (
        "Meena Shah",
        date(2013, 5, 4),
        "+919876543210",
    )
    assert found.details["parent1_phone"] == "+919123456789"
    assert "unknown" not in found.details and "name" not in found.details
    assert found.agreed["agreed_name"] == "Suresh Shah"
    assert found.agreed["agreed_version"] == form.AGREEMENT_VERSION


def test_everything_wrong_is_said_at_once():
    institute = open_institute()
    errors = wrong(institute, name=" ", born="4.5.2013", phone="12", gender="x", city="x" * 81)
    assert errors == {
        "name": "required",
        "born": "date",
        "phone": "phone",
        "gender": "choice",
        "city": "too_long",
    }
    tomorrow = (form.today() + timedelta(days=1)).isoformat()
    assert wrong(institute, born=tomorrow) == {"born": "date"}


def test_a_child_needs_a_parent_and_their_agreement():
    institute = open_institute()
    assert wrong(institute, agreed=False) == {"agreed": "agreement"}
    assert wrong(institute, parent1_name="") == {"parent1_name": "required"}


def test_a_grown_up_needs_neither():
    today = form.today()
    born = date(today.year - 18, today.month, 1).isoformat()
    typed = {"name": "Asha", "born": born, "phone": "9876543210"}
    assert form.read(open_institute(), typed, agreed=False).agreed == form.NOT_AGREED


@pytest.mark.parametrize(("on", "years"), [("2031-05-03", 17), ("2031-05-04", 18)])
def test_age_counts_to_the_day(on, years):
    assert form.age(date(2013, 5, 4), date.fromisoformat(on)) == years


def test_an_institute_changes_its_form():
    head = make()
    institute = open_institute((head, ["head"]))
    question = {"en": "Bus?", "hi": "बस?", "kind": "yes_no"}
    which = {"en": "From where?", "kind": "choice", "choices": ["Friend", "Poster", "Friend"]}
    body = {"hidden": ["school", "parent2_name", "name"], "questions": [question, which]}
    response = api(head).put(inside(institute, "form/"), body, format="json")
    assert response.status_code == 200, response.json()
    found = response.json()
    assert found["hidden"] == ["parent2_name", "school"]  # a name is always asked
    keys = [item["key"] for part in found["parts"] for item in part["items"]]
    assert "school" not in keys and keys[-2:] == ["own1", "own2"]
    assert found["questions"][1]["choices"] == ["Friend", "Poster"]
    filled = form.read(institute, {**CHILD, "own1": True, "own2": "Poster"}, agreed=True)
    assert (filled.details["own1"], filled.details["own2"]) == (True, "Poster")
    assert wrong(institute, own2="Newspaper") == {"own2": "choice"}
    # a question that stays keeps its key when the one before it goes
    body = {"hidden": [], "questions": [found["questions"][1], question]}
    again = api(head).put(inside(institute, "form/"), body, format="json").json()["questions"]
    assert [row["key"] for row in again] == ["own2", "own1"]


def test_only_a_head_changes_the_form():
    desk = make()
    institute = open_institute((desk, ["front_desk"]))
    client = api(desk)
    assert client.get(inside(institute, "form/")).status_code == 200
    body: dict[str, list[str]] = {"hidden": [], "questions": []}
    assert client.put(inside(institute, "form/"), body, format="json").status_code == 403


def test_the_form_has_both_languages_and_no_money():
    words = [word for part in form.PARTS for item in part.items for word in item.label]
    assert all(words)
    text = " ".join(words).casefold()
    assert not any(word in text for word in ("upi", "fee", "pay", "account", "फ़ीस", "भुगतान"))
