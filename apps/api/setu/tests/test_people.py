"""US2: the head builds the team; invitations, roles, and always a head (FR-008 to FR-012)."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from setu.models import Invite, Person, Record
from telegram import fake

from .conftest import HOME, api, chat_of, inside, make, open_institute, place

pytestmark = pytest.mark.django_db


def invite(head: Any, institute: Any, *roles: str, name: str = "Meena") -> str:
    body = {"name": name, "roles": list(roles)}
    response = api(head).post(inside(institute, "invites/"), body, format="json")
    assert response.status_code == 201, response.json()
    return str(response.json()["url"]).rpartition("/")[2]


def accept(user: Any, token: str) -> Any:
    return api(user, code=False).post(f"{HOME}invites/{token}/")


@pytest.fixture
def ravi():
    return make()


@pytest.fixture
def institute(ravi):
    return open_institute((ravi, ["head"]))


def test_an_invitation_works_once(ravi, institute, django_capture_on_commit_callbacks):
    meena = make("Meena Shah", telegram=False)
    token = invite(ravi, institute, "teacher", "front_desk")
    assert token not in str(Invite.objects.of(institute).values().get())  # only its hash is kept
    listed = api(ravi).get(inside(institute, "invites/")).json()
    assert [(row["name"], row["roles"]) for row in listed] == [("Meena", ["front_desk", "teacher"])]
    assert "url" not in listed[0]

    shown = api(meena, code=False).get(f"{HOME}invites/{token}/").json()
    assert shown == {
        "institute": "Ravi Coaching",
        "city": "Bhopal",
        "roles": ["front_desk", "teacher"],
    }
    with django_capture_on_commit_callbacks(execute=True):
        response = accept(meena, token)
    assert response.json() == {"slug": institute.slug}
    assert place(institute, meena).roles == ["front_desk", "teacher"]
    said = fake.texts(chat_of(ravi))[-1]
    assert meena.email in said and "Front desk, Teacher" in said
    # used: for her too, and for anybody else
    assert accept(meena, token).status_code == 404
    assert api(make()).get(f"{HOME}invites/{token}/").status_code == 404
    assert api(ravi).get(inside(institute, "invites/")).json() == []
    # no head and no Telegram: in at once, without a code
    assert api(meena, code=False).get(inside(institute)).json()["gate"] == "open"


def test_a_second_invitation_adds_roles(ravi, institute):
    token = invite(ravi, institute, "teacher")
    accept(ravi, token)
    assert place(institute, ravi).roles == ["head", "teacher"]


def test_an_invitation_ends_after_7_days_or_when_taken_back(ravi, institute):
    late, taken_back = invite(ravi, institute, "teacher"), invite(ravi, institute, "teacher")
    first, second = Invite.objects.of(institute)
    assert api(ravi).delete(inside(institute, f"invites/{second.pk}/")).status_code == 204
    assert accept(make(), taken_back).status_code == 404
    assert first.expires_at - timezone.now() > timedelta(days=6, hours=23)
    Invite.objects.of(institute).update(expires_at=timezone.now())
    assert accept(make(), late).status_code == 404
    assert api(ravi).get(inside(institute, "invites/")).json() == []


def test_unknown_roles_and_none_are_refused(ravi, institute):
    for roles in ([], ["owner"], ["head", "admin"]):
        body = {"name": "Meena", "roles": roles}
        response = api(ravi).post(inside(institute, "invites/"), body, format="json")
        assert response.status_code == 400
    person = place(institute, ravi)
    with pytest.raises(IntegrityError), transaction.atomic():
        person.roles = []
        person.save()


def test_the_head_changes_roles_and_removes(ravi, institute):
    meena = make("Meena Shah")
    accept(meena, invite(ravi, institute, "teacher"))
    url = inside(institute, f"people/{place(institute, meena).pk}/")
    body = api(ravi).patch(url, {"roles": ["page_manager"]}, format="json").json()
    assert (body["roles"], body["email"], body["me"]) == (["page_manager"], meena.email, False)
    assert api(ravi).delete(url).status_code == 204
    # it counts from her next click
    assert api(meena).get(inside(institute)).status_code == 404
    assert api(ravi).delete(url).status_code == 404


def test_an_institute_always_keeps_a_head(ravi, institute):
    url = inside(institute, f"people/{place(institute, ravi).pk}/")
    for response in (
        api(ravi).delete(url),
        api(ravi).patch(url, {"roles": ["teacher"]}, format="json"),
    ):
        assert response.status_code == 409 and response.json() == {"code": "last_head"}
    second = make("Asha")
    accept(second, invite(ravi, institute, "head"))
    assert api(ravi).delete(url).status_code == 204  # now he may leave
    other = inside(institute, f"people/{place(institute, second).pk}/")
    assert api(second).delete(other).json() == {"code": "last_head"}


def test_a_head_whose_account_is_closed_does_not_count(ravi, institute):
    second = make("Asha")
    accept(second, invite(ravi, institute, "head"))
    second.is_active = False
    second.save()
    url = inside(institute, f"people/{place(institute, ravi).pk}/")
    assert api(ravi).delete(url).json() == {"code": "last_head"}


def test_anybody_can_leave_and_only_heads_do_the_rest(ravi, institute):
    meena = make("Meena Shah")
    accept(meena, invite(ravi, institute, "front_desk"))
    client = api(meena, code=False)
    his, hers = place(institute, ravi), place(institute, meena)
    refused = [
        client.patch(inside(institute), {"city": "Goa"}, format="json"),
        client.get(inside(institute, "invites/")),
        client.post(inside(institute, "invites/"), {"name": "X", "roles": ["head"]}, format="json"),
        client.patch(inside(institute, f"people/{hers.pk}/"), {"roles": ["head"]}, format="json"),
        client.delete(inside(institute, f"people/{his.pk}/")),
        client.get(inside(institute, "records/")),
    ]
    assert [(r.status_code, r.json()) for r in refused] == [(403, {"code": "role"})] * 6
    rows = client.get(inside(institute, "people/")).json()
    assert [(row["name"], row["email"], row["me"]) for row in rows] == [
        ("Ravi Verma", None, False),
        ("Meena Shah", None, True),
    ]
    assert client.delete(inside(institute, f"people/{hers.pk}/")).status_code == 204
    assert client.get(inside(institute)).status_code == 404


def test_the_head_corrects_the_details_but_not_the_name(ravi, institute):
    body = {"city": "Indore", "phone": "9123456789", "name": "Other", "status": "paused"}
    response = api(ravi).patch(inside(institute), body, format="json").json()
    assert (response["city"], response["phone"]) == ("Indore", "+919123456789")
    assert (response["name"], response["status"]) == ("Ravi Coaching", "approved")
    assert api(ravi).patch(inside(institute), {"phone": "12"}, format="json").status_code == 400


def test_the_record_says_who_did_what(ravi, institute):
    meena = make("Meena Shah")
    accept(meena, invite(ravi, institute, "teacher"))
    api(ravi).patch(inside(institute), {"address": "5 New Market"}, format="json")
    api(ravi).delete(inside(institute, f"people/{place(institute, meena).pk}/"))
    rows = api(ravi).get(inside(institute, "records/")).json()
    assert [(row["action"], row["actor"], row["subject"]) for row in rows] == [
        ("removed", "Ravi Verma", "Meena Shah"),
        ("details_changed", "Ravi Verma", None),
        ("joined", "Meena Shah", "Meena Shah"),
        ("invited", "Ravi Verma", None),
    ]
    assert rows[1]["detail"] == {"fields": ["address"]}  # which, never what
    meena.delete()
    rows = api(ravi).get(inside(institute, "records/")).json()
    assert (rows[0]["subject"], rows[2]["actor"]) == (None, None)
    with pytest.raises(RuntimeError):
        Record.objects.of(institute).update(action="left")


def test_a_person_can_be_in_two_institutes(ravi, institute):
    other = open_institute((ravi, ["teacher"]), name="City School")
    rows = api(ravi).get(HOME).json()["institutes"]
    assert {(row["name"], *row["roles"]) for row in rows} == {
        ("Ravi Coaching", "head"),
        ("City School", "teacher"),
    }
    assert Person.objects.held_by(ravi).count() == 2
    assert api(ravi, code=False).get(inside(other)).json()["gate"] == "open"
    assert api(ravi, code=False).get(inside(institute)).json()["gate"] == "code"
