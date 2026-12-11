"""US2: from the institute's link to a student in a batch (FR-005, FR-006)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from django.core import mail
from django.db import connection
from django.utils import timezone
from rest_framework.test import APIClient

from setu import registrations
from setu.models import Institute, Registration, Student, StudentAccess
from telegram import fake

from .conftest import (
    CHILD,
    HOME,
    api,
    batch_in,
    chat_of,
    course_in,
    inside,
    make,
    open_institute,
    sent_to,
)


@pytest.fixture
def desk():
    return make("Desk")


@pytest.fixture
def institute(desk):
    return open_institute((make("Asha"), ["head"]), (desk, ["front_desk"]))


def send(user, institute, course, **more):
    body = {"course": course.pk, "answers": CHILD, "agreed": True, "for_self": False, **more}
    url = f"{HOME}open/{institute.slug}/registrations/"
    return api(user, code=False).post(url, body, format="json")


@pytest.mark.django_db
def test_what_anybody_reads(institute):
    shown, hidden = course_in(institute), course_in(institute, "Secret")
    hidden.in_form = False
    hidden.save()
    batch_in(institute, shown, name="Evening group", room="Room 7")
    response = APIClient().get(f"{HOME}open/{institute.slug}/")
    found = response.json()
    assert (found["name"], found["city"]) == (institute.name, institute.city)
    assert [course["name"] for course in found["courses"]] == ["Class 10"]
    for word in ("Evening group", "Room 7", "seats", "Secret", institute.phone):
        assert word not in response.content.decode()
    Institute.objects.filter(pk=institute.pk).update(status="paused")
    assert APIClient().get(f"{HOME}open/{institute.slug}/").status_code == 404


@pytest.mark.django_db
def test_from_the_form_to_the_childs_page(institute, desk, django_capture_on_commit_callbacks):
    course = course_in(institute)
    batch = batch_in(institute, course, room="Room 2")
    father = make("Suresh Shah")
    with django_capture_on_commit_callbacks(execute=True):
        response = send(father, institute, course)
    assert response.status_code == 201, response.json()
    said = fake.texts(chat_of(desk))
    assert any("A new registration came" in text for text in said)
    letters = [*said, *(f"{message.subject} {message.body}" for message in mail.outbox)]
    assert not any(word in text for text in letters for word in ("Meena", "98765", "2013"))
    assert len(mail.outbox) == 1  # the head; the front desk has Telegram

    client = api(desk)
    listed = client.get(inside(institute, "registrations/")).json()
    assert listed["counts"]["new"] == 1 and listed["rows"][0]["name"] == "Meena Shah"
    one = inside(institute, f"registrations/{listed['rows'][0]['id']}/")
    whole = client.get(one).json()
    assert whole["answers"]["parent1_name"] == "Suresh Shah" and whole["agreed_name"]
    assert client.post(f"{one}contact/").json()["status"] == "contact"
    seat = {"course": course.pk, "batch": batch.pk}
    student = client.post(f"{one}accept/", seat, format="json").json()
    year = timezone.localdate().year
    assert (student["number"], student["batch_name"]) == (f"{year}-0001", "10-A")
    assert [(row["name"], row["relation"]) for row in student["accounts"]] == [
        ("Suresh Shah", "parent")
    ]

    mine = api(father, code=False).get(f"{HOME}my/students/").json()
    assert mine[0]["name"] == "Meena Shah" and mine[0]["batch"]["room"] == "Room 2"
    assert (mine[0]["batch"]["starts"], mine[0]["batch"]["days"]) == ("07:00", [1, 3])
    assert api(father, code=False).get(f"{HOME}my/registrations/").json() == []
    # the child's data exists once
    row = Registration.objects.of(institute).get()
    assert (row.name, row.phone, row.details, row.born) == ("", "", {}, None)
    assert client.post(f"{one}accept/", seat, format="json").json() == {"code": "already_decided"}


@pytest.mark.django_db
def test_the_sender_corrects_and_takes_back(institute):
    course, father = course_in(institute), make()
    pk = send(father, institute, course).json()["id"]
    assert send(father, institute, course).json() == {"code": "already_sent"}
    url = f"{HOME}my/registrations/{pk}/"
    client = api(father, code=False)
    assert client.get(url).json()["answers"]["city"] == "Dungarpur"
    body = {
        "course": course.pk,
        "answers": {**CHILD, "city": "Udaipur"},
        "agreed": False,  # it was given when it was sent
        "for_self": False,
    }
    assert client.put(url, body, format="json").status_code == 200
    assert client.get(url).json()["answers"]["city"] == "Udaipur"
    row = Registration.objects.of(institute).get()
    assert (row.agreed_name, row.agreed_at is not None) == ("Suresh Shah", True)
    stranger = api(make(), code=False)
    assert {stranger.get(url).status_code, stranger.delete(url).status_code} == {404}
    assert client.delete(url).status_code == 204
    assert not Registration.objects.of(institute).exists()


@pytest.mark.django_db
def test_declined_with_a_reason_and_waiting(institute, desk, django_capture_on_commit_callbacks):
    father = make()
    row = sent_to(institute, course_in(institute), father)
    client, one = api(desk), inside(institute, f"registrations/{row.pk}/")
    assert client.post(f"{one}decline/", {"reason": " "}, format="json").status_code == 400
    assert client.post(f"{one}waiting/").json()["status"] == "waiting"
    with django_capture_on_commit_callbacks(execute=True):
        client.post(f"{one}decline/", {"reason": "The class is full"}, format="json")
    mine = api(father, code=False).get(f"{HOME}my/registrations/").json()[0]
    assert (mine["status"], mine["reason"]) == ("declined", "The class is full")
    assert "The class is full" in fake.texts(chat_of(father))[-1]
    assert client.post(f"{one}waiting/").json() == {"code": "already_decided"}


@pytest.mark.django_db
def test_the_forgotten_stand_first(institute, desk):
    course = course_in(institute)
    old, newer = sent_to(institute, course), sent_to(institute, course, name="Ravi Shah")
    long_ago = timezone.now() - timedelta(days=3)
    Registration.objects.of(institute).filter(pk=old.pk).update(created_at=long_ago)
    rows = api(desk).get(inside(institute, "registrations/")).json()["rows"]
    assert [(row["id"], row["forgotten"]) for row in rows] == [(old.pk, True), (newer.pk, False)]
    api(desk).get(inside(institute, f"registrations/{old.pk}/"))
    rows = api(desk).get(inside(institute, "registrations/")).json()["rows"]
    assert not any(row["forgotten"] for row in rows)


@pytest.mark.django_db
def test_the_same_child_again_is_noted(institute, desk):
    course = course_in(institute)
    student = registrations.accept(sent_to(institute, course), desk)
    again = sent_to(institute, course, name="meena shah")
    found = api(desk).get(inside(institute, f"registrations/{again.pk}/")).json()
    assert found["same_child"] == [student.number]


@pytest.mark.django_db
def test_a_full_batch_is_chosen_on_purpose(institute, desk):
    course = course_in(institute)
    batch = batch_in(institute, course, seats=1)
    registrations.accept(sent_to(institute, course), desk, batch=batch.pk)
    row = sent_to(institute, course, name="Ravi Shah")
    url = inside(institute, f"registrations/{row.pk}/accept/")
    seat = {"course": course.pk, "batch": batch.pk}
    assert api(desk).post(url, seat, format="json").json() == {"code": "batch_full"}
    assert not Student.objects.of(institute).filter(name="Ravi Shah").exists()
    seat["full_ok"] = True
    assert api(desk).post(url, seat, format="json").status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize("role", ["teacher", "page_manager"])
def test_others_of_the_institute_see_no_registration(role):
    person = make()
    institute = open_institute((person, [role]))
    row = sent_to(institute, course_in(institute))
    client = api(person)
    for rest in ("registrations/", f"registrations/{row.pk}/", "students/", "form/"):
        assert client.get(inside(institute, rest)).status_code == 403, rest


@pytest.mark.django_db
def test_a_paused_institute_decides_nothing(institute):
    course, father = course_in(institute), make()
    row = sent_to(institute, course, father)
    Institute.objects.filter(pk=institute.pk).update(status="paused")
    assert send(father, institute, course).status_code == 404
    client = api(father, code=False)
    assert client.get(f"{HOME}my/registrations/").json()[0]["paused"] is True
    assert client.delete(f"{HOME}my/registrations/{row.pk}/").json() == {"code": "paused"}


@pytest.mark.django_db
def test_an_account_that_is_deleted(institute, desk):
    course, father = course_in(institute), make()
    registrations.accept(sent_to(institute, course, father), desk)
    sent_to(institute, course, father, name="Ravi Shah")
    father.delete()
    assert Student.objects.of(institute).count() == 1
    assert not StudentAccess.objects.of(institute).exists()
    assert not Registration.objects.of(institute).undecided().exists()


def in_parallel(work, items):
    def one(item):
        try:
            return work(item)
        finally:
            connection.close()

    with ThreadPoolExecutor(8) as pool:
        return list(pool.map(one, items))


@pytest.mark.django_db(transaction=True)
def test_many_at_once_have_numbers_without_gaps(institute, desk):
    course = course_in(institute)
    rows = [sent_to(institute, course, name=f"Student {n}") for n in range(50)]
    numbers = in_parallel(lambda row: registrations.accept(row, desk).number, rows)
    year = timezone.localdate().year
    assert sorted(numbers) == [f"{year}-{n:04}" for n in range(1, 51)]


@pytest.mark.django_db(transaction=True)
def test_two_accept_the_same_one(institute, desk):
    row = sent_to(institute, course_in(institute))

    def accept(_):
        try:
            return registrations.accept(row, desk).number
        except registrations.Refused as error:
            return error.code

    found = in_parallel(accept, range(4))
    assert sorted(found)[1:] == ["already_decided"] * 3
    assert Student.objects.of(institute).count() == 1
