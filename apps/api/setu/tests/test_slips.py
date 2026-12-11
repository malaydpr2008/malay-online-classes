"""US5: slips, papers, the photo and the file for Excel (FR-010, FR-011)."""

from __future__ import annotations

import csv
import io
import re
from datetime import timedelta

import pypdfium2
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image

from setu import slips, student_papers, students, tasks
from setu.models import Institute, JoinCode, Person, Record, StudentAccess, StudentLog, StudentPaper

from .conftest import HOME, answers, api, batch_in, inside, make, open_institute, photo, student_in
from .conftest import place as place_of

pytestmark = pytest.mark.django_db
CODE = re.compile(r"[2-9A-HJ-NP-Z]{4}-[2-9A-HJ-NP-Z]{4}")


@pytest.fixture
def head():
    return make("Asha Head")


@pytest.fixture
def institute(head):
    return open_institute((head, ["head"]))


@pytest.fixture
def student(institute):
    return student_in(institute)["student"]


def words_in(content: bytes) -> str:
    pages = pypdfium2.PdfDocument(content)
    return "\n".join(page.get_textpage().get_text_range() for page in pages)


# ── The joining slip ─────────────────────────────────────────────────────────────────────────


def test_from_the_slip_to_the_childs_page(institute, head, student):
    response = api(head).post(inside(institute, f"students/{student.pk}/slip/?language=en"))
    assert (response.status_code, response["Content-Type"]) == (200, "application/pdf")
    assert response["Content-Disposition"].startswith("attachment")
    found = CODE.search(words_in(response.content))
    assert found, words_in(response.content)
    code = found.group()
    assert code.replace("-", "") not in str(JoinCode.objects.of(institute).values())

    mother = make("Rekha Shah")
    client = api(mother, code=False)
    url = f"{HOME}join/{code.lower().replace('-', ' ')}/"
    assert client.get(url).json() == {"institute": institute.name, "name": "Meena"}
    assert client.post(url, {"relation": "parent"}, format="json").status_code == 204
    assert client.get(f"{HOME}my/students/").json()[0]["name"] == "Meena Shah"
    # once only, and the second person isn't told why
    other = api(make(), code=False)
    assert other.get(url).status_code == 404
    late = other.post(url, {"relation": "parent"}, format="json")
    assert (late.status_code, late.json()) == (409, {"code": "slip_gone"})
    log = StudentLog.objects.of(institute).filter(student=student)
    assert {"slip", "connected"} <= set(log.values_list("action", flat=True))


def test_a_new_slip_ends_the_old_one(head, student):
    _, first = slips.make(student, head)
    _, second = slips.make(student, head)
    assert slips.find(first) is None
    assert slips.find(slips.shown(second)) is not None


def test_a_slip_ends_after_thirty_days_and_with_a_pause(institute, head, student):
    row, code = slips.make(student, head)
    Institute.objects.filter(pk=institute.pk).update(status="paused")
    assert slips.find(code) is None
    Institute.objects.filter(pk=institute.pk).update(status="approved")
    assert slips.find(code) is not None
    old = timezone.now() - timedelta(minutes=1)
    JoinCode.objects.of(institute).filter(pk=row.pk).update(expires_at=old)
    assert slips.find(code) is None
    tasks.purge()
    assert not JoinCode.objects.of(institute).exists()


def test_who_is_connected_keeps_the_slip_for_somebody_else(institute, head):
    there = student_in(institute)
    _, code = slips.make(there["student"], head)
    url = f"{HOME}join/{code}/"
    again = api(there["parent"], code=False).post(url, {"relation": "parent"}, format="json")
    assert again.json() == {"code": "already_connected"}
    assert slips.find(code) is not None
    assert StudentAccess.objects.of(institute).filter(student=there["student"]).count() == 1


def test_codes_cannot_be_tried_out():
    client = api(make(), code=False)
    codes = [client.get(f"{HOME}join/ABCD{n:04}/").status_code for n in range(21)]
    assert codes == [404] * 20 + [429]


# ── Papers and the photo ─────────────────────────────────────────────────────────────────────


def put(client, institute, student, file, kind="paper", name="Mark sheet"):
    url = inside(institute, f"students/{student.pk}/papers/")
    return client.post(url, {"kind": kind, "name": name, "file": file}, format="multipart")


def pdf_file(size: int = 1000) -> SimpleUploadedFile:
    return SimpleUploadedFile("sheet.pdf", b"%PDF-1.7" + b"0" * (size - 8))


def test_a_new_photo_takes_the_place_of_the_old_one(institute, head, student):
    client = api(head)
    first = put(client, institute, student, photo(), "photo", "").json()
    second = put(client, institute, student, photo((900, 1800)), "photo", "").json()
    one = inside(institute, f"students/{student.pk}/")
    kept = client.get(one).json()["papers"]
    assert [row["id"] for row in kept] == [second["id"]] != [first["id"]]
    seen = client.get(f"{one}papers/{second['id']}/")
    assert (seen["Content-Type"], seen["X-Content-Type-Options"]) == ("image/jpeg", "nosniff")
    assert Image.open(io.BytesIO(seen.content)).size == (240, 480)


def test_papers_are_limited_and_leave_again(institute, head, student):
    client = api(head)
    made = [put(client, institute, student, pdf_file()) for _ in range(student_papers.MAX_PAPERS)]
    assert {row.status_code for row in made} == {201}
    assert put(client, institute, student, pdf_file()).json() == {"code": "too_many"}
    assert put(client, institute, student, photo(), "photo", "").status_code == 201
    url = inside(institute, f"students/{student.pk}/papers/{made[0].json()['id']}/")
    assert client.get(url)["Content-Disposition"].startswith("attachment")
    assert client.delete(url).status_code == 204
    assert put(client, institute, student, photo((3200, 100))).status_code == 201
    sides = [
        max(Image.open(io.BytesIO(bytes(row.content))).size)
        for row in StudentPaper.objects.of(institute).filter(type="image/jpeg")
    ]
    assert sorted(sides) == [480, 1600]


@pytest.mark.parametrize(
    ("file", "kind", "code"),
    [
        (lambda: pdf_file(student_papers.PDF_MAX + 1), "paper", "too_large"),
        (pdf_file, "photo", "not_readable"),
        (lambda: SimpleUploadedFile("x.jpg", b"<script>"), "paper", "not_readable"),
    ],
)
def test_what_is_not_taken(institute, head, student, file, kind, code):
    response = put(api(head), institute, student, file(), kind)
    assert (response.status_code, response.json()) == (400, {"file": [code]})


def test_a_teacher_sees_the_photos_of_their_own_batch_only(head):
    ravi = make("Ravi")
    institute = open_institute((head, ["head"]), (ravi, ["teacher"]))
    there = student_in(institute)
    student, desk, client = there["student"], api(head), api(ravi)
    picture = put(desk, institute, student, photo(), "photo", "").json()["id"]
    sheet = put(desk, institute, student, pdf_file()).json()["id"]
    foreign = inside(institute, f"batches/{there['batch'].pk}/photos/{picture}/")
    assert client.get(foreign).status_code == 404
    own = batch_in(institute, there["course"], name="Own", teacher=place_of(institute, ravi).pk)
    students.move(student, ravi, course=there["course"].pk, batch=own.pk)
    listed = client.get(inside(institute, f"batches/{own.pk}/students/")).json()
    assert listed[0]["photo"] == picture
    assert client.get(inside(institute, f"batches/{own.pk}/photos/{picture}/")).status_code == 200
    assert client.get(inside(institute, f"batches/{own.pk}/photos/{sheet}/")).status_code == 404
    whole = inside(institute, f"students/{student.pk}/papers/{picture}/")
    assert client.get(whole).status_code == 403


# ── The file for Excel ───────────────────────────────────────────────────────────────────────


def test_the_file_for_excel(institute, head):
    there = student_in(institute)
    evil = answers(institute, name="=1+1", city="मुंबई")
    students.add(institute, head, evil, course=there["course"].pk, batch=None)
    response = api(head).get(inside(institute, "students.csv?language=hi"))
    assert response["Content-Type"] == "text/csv; charset=utf-8"
    assert response.content.startswith(b"\xef\xbb\xbf")
    rows = list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))
    assert rows[0][0] == "विद्यार्थी क्रमांक"
    assert {len(row) for row in rows} == {len(rows[0])}
    assert "Meena Shah" in rows[1] and "98765 43210" in rows[1]
    assert "'=1+1" in rows[2] and "मुंबई" in rows[2]
    note = Record.objects.of(institute).first()
    assert note is not None
    assert (note.action, note.detail) == ("students_downloaded", {"count": 2})


def test_only_a_head_takes_the_list_home(institute):
    desk = make()
    Person.objects.create(institute=institute, user=desk, roles=["front_desk"])
    assert api(desk).get(inside(institute, "students.csv")).status_code == 403
