"""Slice 026 delivery B: attendance on a phone, the month's sheet, and what families see."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import pytest

from setu import attendance, documents, registrations, students
from setu.models import ClassDayLog, Person, Record

from .conftest import api, batch_in, course_in, inside, make, open_institute, sent_to

pytestmark = pytest.mark.django_db
MONDAY = date(2027, 4, 5)


@pytest.fixture
def people():
    return {
        "head": make("Asha"),
        "desk": make("Desk"),
        "teacher": make("Ravi"),
        "other": make("Mohan"),
    }


@pytest.fixture
def institute(people):
    return open_institute(
        (people["head"], ["head"]),
        (people["desk"], ["front_desk"]),
        (people["teacher"], ["teacher"]),
        (people["other"], ["teacher"]),
    )


def person(institute, user) -> Person:
    return Person.objects.of(institute).get(user=user)


@pytest.fixture
def batch(institute, people):
    course = course_in(institute)
    teacher = person(institute, people["teacher"])
    return batch_in(institute, course, days=[1, 3, 5], teacher=teacher.pk)


def children(institute, batch, count: int, desk):
    made = []
    for n in range(count):
        row = sent_to(institute, batch.course, name=f"Student {n:02}")
        made.append(registrations.accept(row, desk, batch=batch.pk))
    return made


def on_day(monkeypatch, day: date) -> None:
    monkeypatch.setattr(attendance, "today", lambda: day)


def test_everybody_is_present_but_those_tapped(institute, batch, people, monkeypatch):
    on_day(monkeypatch, MONDAY)
    kids = children(institute, batch, 5, people["desk"])
    teacher = person(institute, people["teacher"])
    day = attendance.save_day(batch, MONDAY, teacher, [kids[1].pk, kids[3].pk])
    marks = {line.student.pk: line.present for line in day.lines}
    assert marks == {kid.pk: kid not in (kids[1], kids[3]) for kid in kids}
    again = attendance.save_day(batch, MONDAY, teacher, [kids[1].pk])  # Kid 3 came late
    assert sum(1 for line in again.lines if line.present is False) == 1
    log = list(ClassDayLog.objects.of(institute).order_by("created_at", "pk"))
    assert [(row.absent, row.changed) for row in log] == [(2, []), (1, [kids[3].number])]


def test_a_teacher_has_until_the_end_of_the_next_day(institute, batch, people, monkeypatch):
    kids = children(institute, batch, 2, people["desk"])
    teacher, desk = person(institute, people["teacher"]), person(institute, people["desk"])
    on_day(monkeypatch, MONDAY + timedelta(days=1))
    attendance.save_day(batch, MONDAY, teacher, [])
    on_day(monkeypatch, MONDAY + timedelta(days=2))
    with pytest.raises(attendance.Refused, match="day_closed"):
        attendance.save_day(batch, MONDAY, teacher, [kids[0].pk])
    attendance.save_day(batch, MONDAY, desk, [kids[0].pk])  # the desk still can
    with pytest.raises(attendance.Refused, match="future"):
        attendance.save_day(batch, MONDAY + timedelta(days=3), desk, [])


def test_only_students_of_the_list_can_be_absent(institute, batch, people, monkeypatch):
    on_day(monkeypatch, MONDAY)
    desk = person(institute, people["desk"])
    with pytest.raises(attendance.Refused, match="empty"):
        attendance.save_day(batch, MONDAY, desk, [])
    children(institute, batch, 1, people["desk"])
    stranger = students.Student.objects.of(institute).first()
    assert stranger is not None
    with pytest.raises(attendance.Refused, match="not_in_batch"):
        attendance.save_day(batch, MONDAY, desk, [stranger.pk + 999])


def test_who_is_on_the_list_of_a_day(institute, batch, people, monkeypatch):
    on_day(monkeypatch, MONDAY)
    kids = children(institute, batch, 3, people["desk"])
    desk = person(institute, people["desk"])
    attendance.save_day(batch, MONDAY, desk, [])
    students.set_left(kids[0], people["desk"], True)
    late = children(institute, batch, 1, people["desk"])[0]
    lines = {line.student.pk: line.present for line in attendance.day_of(batch, MONDAY).lines}
    assert lines[kids[0].pk] is True  # marked then, left since
    assert lines[late.pk] is None  # joined since: not marked that day
    fresh = attendance.day_of(batch, MONDAY + timedelta(days=2)).lines
    assert {line.student.pk for line in fresh} == {kids[1].pk, kids[2].pk, late.pk}


def test_today_shows_the_batches_with_class(institute, batch, people, monkeypatch):
    on_day(monkeypatch, MONDAY)
    other = batch_in(institute, batch.course, name="10-B", days=[2])
    children(institute, batch, 2, people["desk"])
    head, teacher = person(institute, people["head"]), person(institute, people["teacher"])
    assert [row.batch.pk for row in attendance.today_for(institute, head)] == [batch.pk]
    attendance.save_day(batch, MONDAY, teacher, [])
    [row] = attendance.today_for(institute, teacher)
    assert (row.marked, row.students, row.absent) == (True, 2, 0)
    monkeypatch.setattr(attendance, "today", lambda: MONDAY + timedelta(days=1))
    assert [row.batch.pk for row in attendance.today_for(institute, head)] == [other.pk]
    assert attendance.today_for(institute, teacher) == []


def test_the_month(institute, batch, people, monkeypatch):
    kids = children(institute, batch, 2, people["desk"])
    desk = person(institute, people["desk"])
    for offset, away in ((0, [kids[0].pk]), (2, []), (4, [kids[0].pk])):
        on_day(monkeypatch, MONDAY + timedelta(days=offset))
        attendance.save_day(batch, MONDAY + timedelta(days=offset), desk, away)
    sheet = attendance.month_of(batch, 2027, 4)
    assert sheet.days == [MONDAY, MONDAY + timedelta(days=2), MONDAY + timedelta(days=4)]
    rows = {student.pk: (cells, present) for student, cells, present in sheet.rows}
    assert rows[kids[0].pk] == ([False, True, False], 1)
    assert rows[kids[1].pk] == ([True, True, True], 3)
    family = attendance.of_student(kids[0])
    assert family[0] == {
        "month": "2027-04",
        "marked": 3,
        "present": 1,
        "absent_days": [MONDAY, MONDAY + timedelta(days=4)],
    }
    assert family[1]["month"] == "2027-03"


# ── The API ──────────────────────────────────────────────────────────────────────────────────


def day_url(institute, batch, day: date) -> str:
    return inside(institute, f"batches/{batch.pk}/days/{day.isoformat()}/")


def test_a_teacher_marks_only_their_own_batch(institute, batch, people):
    children(institute, batch, 3, people["desk"])
    today = documents.today()
    mine = api(people["teacher"]).get(day_url(institute, batch, today))
    assert mine.status_code == 200
    assert [line["present"] for line in mine.json()["students"]] == [None] * 3
    absent = [mine.json()["students"][0]["id"]]
    saved = api(people["teacher"]).put(
        day_url(institute, batch, today), {"absent": absent}, format="json"
    )
    assert saved.status_code == 200
    assert [line["present"] for line in saved.json()["students"]].count(False) == 1
    for method in ("get", "put"):
        other = getattr(api(people["other"]), method)(
            day_url(institute, batch, today), {"absent": []}, format="json"
        )
        assert other.status_code == 404
    assert api(people["other"]).get(inside(institute, "today/")).json()["rows"] == []


def test_the_desk_reads_the_history_and_the_head_downloads(institute, batch, people):
    children(institute, batch, 2, people["desk"])
    today = documents.today()
    api(people["desk"]).put(day_url(institute, batch, today), {"absent": []}, format="json")
    log = api(people["desk"]).get(day_url(institute, batch, today) + "log/").json()
    assert [(row["absent"], row["by"]) for row in log] == [(0, "Desk")]
    month = today.strftime("%Y-%m")
    pdf = api(people["teacher"]).get(
        inside(institute, f"batches/{batch.pk}/attendance.pdf"), {"month": month}
    )
    assert (pdf.status_code, pdf.content[:4]) == (200, b"%PDF")
    url = inside(institute, f"batches/{batch.pk}/attendance.csv")
    assert api(people["teacher"]).get(url).status_code == 403
    text = api(people["head"]).get(url, {"month": month}).content.decode("utf-8-sig")
    assert "Student 00" in text and ",P,1" in text
    assert Record.objects.of(institute).filter(action="attendance_downloaded").exists()


def test_a_wrong_date_is_not_found(institute, batch, people):
    assert (
        api(people["desk"]).get(inside(institute, f"batches/{batch.pk}/days/tomorrow/")).status_code
        == 404
    )


# ── Families (FR-010) ────────────────────────────────────────────────────────────────────────


def test_a_family_sees_attendance_and_its_own_papers(institute, batch, people):
    parent = make("Suresh")
    row = sent_to(institute, batch.course, parent, name="Meena")
    meena = registrations.accept(row, people["desk"], batch=batch.pk)
    documents.save_settings(
        institute,
        people["head"],
        {"signer_name": "Asha", "signer_title": "", "receipt_note": "", "kinds": ["receipt"]},
    )
    common: dict[str, Any] = {"purpose": "Fee", "rupees": 100, "way": "cash", "language": "en"}
    mine = documents.make_receipt(
        institute, people["desk"], received_from="S", student=meena, **common
    )
    gone = documents.make_receipt(
        institute, people["desk"], received_from="S", student=meena, **common
    )
    documents.cancel(gone, people["head"], "Wrong")
    loose = documents.make_receipt(institute, people["desk"], received_from="Somebody", **common)
    api(people["desk"]).put(
        day_url(institute, batch, documents.today()), {"absent": [meena.pk]}, format="json"
    )

    [child] = api(parent).get("/api/v1/setu/my/students/").json()
    assert child["attendance"][0]["marked"] == 1
    assert child["attendance"][0]["absent_days"] == [documents.today().isoformat()]
    assert [paper["id"] for paper in child["documents"]] == [mine.pk]
    own = f"/api/v1/setu/my/students/{meena.pk}/documents/"
    assert api(parent).get(f"{own}{mine.pk}.pdf").status_code == 200
    for other in (gone, loose):
        assert api(parent).get(f"{own}{other.pk}.pdf").status_code == 404
    assert api(make("Stranger")).get(f"{own}{mine.pk}.pdf").status_code == 404
