"""US1, US3, US4: courses, batches and students; and the pairs in PostgreSQL (FR-002)."""

from __future__ import annotations

import pytest
from django.apps import apps
from django.db import IntegrityError, connection, transaction

from setu import courses, students
from setu.models import Batch, Person, Record, Student, StudentAccess, StudentLog

from .conftest import (
    CHILD,
    answers,
    api,
    batch_in,
    course_in,
    inside,
    make,
    open_institute,
    place,
    student_in,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def head():
    return make("Asha Head")


@pytest.fixture
def institute(head):
    return open_institute((head, ["head"]))


# ── The database keeps institutes apart ──────────────────────────────────────────────────────


def references():
    """(child table, column, parent table) of every reference between two tables of institutes."""
    tables = {
        model: model._meta.db_table
        for model in apps.get_app_config("setu").get_models()
        if any(field.name == "institute" for field in model._meta.get_fields())
    }
    return {
        (table, field.column, tables[field.related_model])
        for model, table in tables.items()
        for field in model._meta.local_fields
        if field.related_model in tables
    }


def test_every_reference_is_a_pair_in_postgresql():
    query = """
        SELECT c.conrelid::regclass::text, a.attname, c.confrelid::regclass::text
        FROM pg_constraint c
        JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = c.conkey[2]
        JOIN pg_attribute i ON i.attrelid = c.conrelid AND i.attnum = c.conkey[1]
        WHERE c.contype = 'f' AND cardinality(c.conkey) = 2 AND i.attname = 'institute_id'
    """
    with connection.cursor() as cursor:
        cursor.execute(query)
        found = set(cursor.fetchall())
    assert references() == found
    assert len(found) >= 8


def test_a_row_cannot_point_into_another_institute(institute):
    other = student_in(open_institute(name="Other"))
    ours = student_in(institute)
    for change in ({"course": other["course"]}, {"batch": other["batch"]}):
        with pytest.raises(IntegrityError), transaction.atomic():
            Student.objects.of(institute).filter(pk=ours["student"].pk).update(**change)
            with connection.cursor() as cursor:
                cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")


# ── Courses and batches ──────────────────────────────────────────────────────────────────────


def test_a_course_and_its_batches(institute, head):
    client = api(head)
    body = {"name": "Class 10", "subjects": ["Maths", "Science"]}
    course = client.post(inside(institute, "courses/"), body, format="json").json()
    again = client.post(inside(institute, "courses/"), {"name": "class 10"}, format="json")
    assert again.json() == {"code": "name_taken"}
    teacher = make("Ravi")
    values = {
        "name": "10-A",
        "course": course["id"],
        "days": [3, 1, 3],
        "starts": "07:00",
        "ends": "09:00",
        "teacher": place(institute, head).pk,
        "seats": 30,
    }
    batch = client.post(inside(institute, "batches/"), values, format="json").json()
    assert (batch["days"], batch["starts"], batch["taken"]) == ([1, 3], "07:00", 0)
    assert batch["teacher"]["name"] == "Asha Head"
    wrong = client.patch(
        inside(institute, f"batches/{batch['id']}/"), {"ends": "06:00"}, format="json"
    )
    assert wrong.json() == {"code": "times"}
    assert api(teacher).get(inside(institute, "batches/")).status_code == 404


def test_what_is_used_is_not_deleted(institute, head):
    there = student_in(institute)
    client = api(head)
    for rest in (f"courses/{there['course'].pk}/", f"batches/{there['batch'].pk}/"):
        assert client.delete(inside(institute, rest)).json() == {"code": "in_use"}
    batch = inside(institute, f"batches/{there['batch'].pk}/")
    assert client.patch(batch, {"closed": True}, format="json").json()["closed"] is True
    assert Student.objects.of(institute).filter(batch=there["batch"]).exists()
    empty = course_in(institute, "Class 11")
    assert client.delete(inside(institute, f"courses/{empty.pk}/")).status_code == 204


def test_a_course_of_another_institute_is_not_found(institute, head):
    theirs = course_in(open_institute())
    body = {"name": "A", "course": theirs.pk, "days": [1], "starts": "07:00", "ends": "08:00"}
    response = api(head).post(inside(institute, "batches/"), {**body, "seats": 5}, format="json")
    assert response.json() == {"code": "course_gone"}


def test_a_teacher_sees_only_their_own_batches():
    ravi = make("Ravi")
    institute = open_institute((ravi, ["teacher"]))
    there = student_in(institute)
    own = batch_in(institute, there["course"], name="Own", teacher=place(institute, ravi).pk)
    students.move(there["student"], ravi, course=there["course"].pk, batch=own.pk)
    client = api(ravi)
    assert [row["name"] for row in client.get(inside(institute, "batches/")).json()] == ["Own"]
    seen = client.get(inside(institute, f"batches/{own.pk}/students/")).json()
    assert seen == [
        {"number": there["student"].number, "name": "Meena Shah", "photo": there["photo"].pk}
    ]
    other = inside(institute, f"batches/{there['batch'].pk}/students/")
    assert client.get(other).status_code == 404
    assert client.post(inside(institute, "batches/"), {}, format="json").status_code == 403


def test_a_teacher_who_is_removed_leaves_the_batch():
    ravi = make("Ravi")
    institute = open_institute((ravi, ["teacher"]))
    batch = batch_in(institute, course_in(institute), teacher=place(institute, ravi).pk)
    place(institute, ravi).delete()
    assert Batch.objects.of(institute).get(pk=batch.pk).teacher is None


# ── Students ─────────────────────────────────────────────────────────────────────────────────


def add(client, institute, course, **more):
    body = {"course": course.pk, "answers": CHILD, "agreed": True, **more}
    return client.post(inside(institute, "students/"), body, format="json")


def test_a_student_is_added_at_the_counter(institute, head):
    course = course_in(institute)
    batch = batch_in(institute, course)
    response = add(api(head), institute, course, batch=batch.pk)
    assert response.status_code == 201, response.json()
    found = response.json()
    assert (found["batch_name"], found["accounts"]) == ("10-A", [])
    bad = add(api(head), institute, course, answers={**CHILD, "born": ""})
    assert (bad.status_code, bad.json()) == (400, {"born": ["required"]})


@pytest.mark.parametrize(
    "text", ["meena", "SHAH mee", "suresh", "98765 43210", "+91 91234-56789", "6789", "-0001"]
)
def test_the_search_finds(institute, head, text):
    student_in(institute)
    found = api(head).get(inside(institute, "students/"), {"q": text}).json()
    assert [row["name"] for row in found["rows"]] == ["Meena Shah"], text


def test_the_search_finds_hindi_and_nothing_else(institute, head):
    student_in(institute)
    course = course_in(institute, "Class 11")
    students.add(institute, head, answers(institute, name="मीना शाह"), course=course.pk, batch=None)
    client, url = api(head), inside(institute, "students/")
    assert client.get(url, {"q": "मीना"}).json()["total"] == 1
    assert client.get(url, {"q": "nobody"}).json()["rows"] == []
    assert client.get(url, {"course": course.pk}).json()["total"] == 1
    assert client.get(url, {"page": "99"}).json()["pages"] == 1


def test_a_change_and_the_history(institute, head):
    student = student_in(institute)["student"]
    client, one = api(head), inside(institute, f"students/{student.pk}/")
    client.get(one)
    client.get(one)  # once an hour is enough
    body = {"answers": {**CHILD, "phone": "9000000001", "parent2_name": "Rekha Shah"}}
    changed = client.patch(one, body, format="json").json()
    assert changed["answers"]["parent2_name"] == "Rekha Shah"
    assert changed["agreed_name"] == "Suresh Shah"  # the agreement given before stays
    log = client.get(f"{one}log/").json()
    actions = [row["action"] for row in log]
    assert actions[:2] == ["changed", "opened"] and actions.count("opened") == 1
    assert log[0]["detail"] == {"fields": ["phone", "parent2_name"]}
    assert "9000000001" not in str(log)
    assert client.get(inside(institute, "students/"), {"q": "rekha"}).json()["total"] == 1


def test_an_answer_that_is_not_asked_any_more_stays(institute, head):
    student = student_in(institute)["student"]
    courses.change_form(institute, head, ["city"], [])
    one = inside(institute, f"students/{student.pk}/")
    body = {"answers": {**CHILD, "name": "Meena K Shah"}}
    changed = api(head).patch(one, body, format="json").json()
    assert (changed["name"], changed["answers"]["city"]) == ("Meena K Shah", "Dungarpur")


def test_into_another_batch_and_out(institute, head):
    there = student_in(institute)
    evening = batch_in(institute, there["course"], name="Evening")
    one = inside(institute, f"students/{there['student'].pk}/")
    seat = {"course": there["course"].pk, "batch": evening.pk}
    client = api(head)
    assert client.patch(one, {"seat": seat}, format="json").json()["batch_name"] == "Evening"
    assert client.patch(one, {"left": True}, format="json").json()["status"] == "left"
    assert courses.taken(institute) == {}
    assert client.get(inside(institute, "students/")).json()["total"] == 0
    back = client.patch(one, {"left": False}, format="json").json()
    assert (back["status"], back["batch"]) == ("active", None)


def test_only_a_head_deletes_and_says_why(institute, head):
    desk = make()
    there = student_in(institute)
    one = inside(institute, f"students/{there['student'].pk}/")
    Person.objects.create(institute=institute, user=desk, roles=["front_desk"])
    assert api(desk).delete(f"{one}?reason=twice").status_code == 403
    assert api(head).delete(one).json() == {"code": "reason_missing"}
    assert api(head).delete(f"{one}?reason=twice").status_code == 204
    assert not StudentLog.objects.of(institute).exists()
    note = Record.objects.of(institute).first()
    assert note is not None and note.detail["reason"] == "twice"
    assert "Meena" not in str(note.detail)
    # the number isn't given out again
    again = students.add(institute, head, answers(institute), course=there["course"].pk, batch=None)
    assert again.number.endswith("-0002")


def test_an_account_is_taken_off_a_student(institute, head):
    there = student_in(institute)
    url = inside(institute, f"students/{there['student'].pk}/access/{there['access'].pk}/")
    assert api(head).delete(url).status_code == 204
    assert not StudentAccess.objects.held_by(there["parent"]).exists()
    assert api(there["parent"], code=False).get("/api/v1/setu/my/students/").json() == []


def test_the_owner_sees_a_number_only(institute):
    student_in(institute)
    assert Student.objects.headcount() == {institute.pk: 1}
