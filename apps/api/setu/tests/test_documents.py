"""Slice 026 delivery A: receipts, numbers per financial year, cancelling, the public check."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from setu import documents, numbers, words
from setu.models import Record, StudentLog

from .conftest import api, inside, make, open_institute, student_in
from .test_registering import in_parallel

pytestmark = pytest.mark.django_db
APP = Path(documents.__file__).parent
CHECK = "/api/v1/check/"


@pytest.fixture
def desk():
    return make("Desk")


@pytest.fixture
def head():
    return make("Asha")


@pytest.fixture
def institute(head, desk):
    institute = open_institute(
        (head, ["head"]), (desk, ["front_desk"]), (make("Ravi"), ["teacher"])
    )
    documents.save_settings(
        institute,
        head,
        {
            "signer_name": "Asha Verma",
            "signer_title": "Head",
            "receipt_note": "Fees once paid are not returned.",
            "kinds": ["receipt", "card"],
        },
    )
    return institute


def receipt(institute, by, **more):
    values = {
        "received_from": "Suresh Shah",
        "purpose": "Fee for April",
        "rupees": 1500,
        "way": "cash",
        "language": "en",
        **more,
    }
    return documents.make_receipt(institute, by, **values)


def on_day(monkeypatch, day: date) -> None:
    monkeypatch.setattr(documents, "today", lambda: day)


# ── Amounts in words (research R4) ───────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("rupees", "english", "hindi"),
    [
        (1, "Rupees One only", "एक रुपया मात्र"),
        (21, "Rupees Twenty One only", "इक्कीस रुपये मात्र"),
        (100, "Rupees One Hundred only", "एक सौ रुपये मात्र"),
        (1500, "Rupees One Thousand Five Hundred only", "एक हज़ार पाँच सौ रुपये मात्र"),
        (45_678, "Rupees Forty Five Thousand Six Hundred Seventy Eight only",
         "पैंतालीस हज़ार छह सौ अठहत्तर रुपये मात्र"),
        (1_00_000, "Rupees One Lakh only", "एक लाख रुपये मात्र"),
        (10_00_000, "Rupees Ten Lakh only", "दस लाख रुपये मात्र"),
    ],
)  # fmt: skip
def test_amounts_in_words(rupees, english, hindi):
    assert words.in_words(rupees, "en") == english
    assert words.in_words(rupees, "hi") == hindi


def test_the_hindi_table_has_a_word_for_each_number():
    assert len(words.HINDI) == 100
    assert len(set(words.HINDI)) == 100
    assert (words.HINDI[49], words.HINDI[79], words.HINDI[99]) == ("उनचास", "उन्यासी", "निन्यानवे")


def test_figures_are_grouped_the_indian_way():
    assert [words.in_figures(n) for n in (7, 1500, 1_20_500, 10_00_000)] == [
        "₹7",
        "₹1,500",
        "₹1,20,500",
        "₹10,00,000",
    ]


@pytest.mark.parametrize("rupees", [0, -5, 10_00_001])
def test_no_words_for_impossible_amounts(rupees):
    with pytest.raises(ValueError):
        words.in_words(rupees, "en")


# ── Numbers per financial year (research R2) ─────────────────────────────────────────────────


def test_financial_years_start_in_april():
    assert numbers.financial_year(date(2027, 3, 31)) == 2026
    assert numbers.financial_year(date(2027, 4, 1)) == 2027
    assert numbers.fy_label(2099) == "2099-00"


def test_receipts_count_up_and_start_again_in_april(institute, desk, monkeypatch):
    on_day(monkeypatch, date(2027, 4, 2))
    first = receipt(institute, desk)
    second = receipt(institute, desk)
    late = receipt(institute, desk, day=date(2027, 3, 31))  # a paper from before April
    assert (first.number, second.number) == ("2027-28/0001", "2027-28/0002")
    assert (late.number, late.fy) == ("2026-27/0001", 2026)


def test_a_receipt_is_dated_at_most_thirty_days_back_and_never_ahead(institute, desk, monkeypatch):
    on_day(monkeypatch, date(2027, 5, 31))
    receipt(institute, desk, day=date(2027, 5, 1))
    for day in (date(2027, 4, 30), date(2027, 6, 1)):
        with pytest.raises(documents.Refused, match="receipt_date"):
            receipt(institute, desk, day=day)


@pytest.mark.django_db(transaction=True)
def test_fifty_at_once_have_numbers_without_gaps(institute, desk):
    made = in_parallel(lambda n: receipt(institute, desk, rupees=n + 1).number, range(50))
    year = numbers.financial_year(documents.today())
    assert sorted(made) == [f"{numbers.fy_label(year)}/{n:04}" for n in range(1, 51)]


@pytest.mark.django_db(transaction=True)
def test_two_financial_years_at_once_stay_apart(institute, desk, monkeypatch):
    on_day(monkeypatch, date(2027, 4, 10))
    days = [date(2027, 3, 31), date(2027, 4, 1)] * 10
    made = in_parallel(lambda day: receipt(institute, desk, day=day).number, days)
    assert sorted(made) == sorted(
        [f"2026-27/{n:04}" for n in range(1, 11)] + [f"2027-28/{n:04}" for n in range(1, 11)]
    )


# ── Made once, cancelled, never changed ──────────────────────────────────────────────────────


def test_a_receipt_keeps_what_it_printed(institute, desk, head):
    student = student_in(institute)["student"]
    row = receipt(institute, desk, student=student, received_from="Suresh Shah", way="upi",
                  reference="UPI 123")  # fmt: skip
    documents.save_settings(
        institute, head, {"signer_name": "Somebody new", "signer_title": "", "receipt_note": "",
                          "kinds": ["receipt"]},
    )  # fmt: skip
    row.refresh_from_db()
    assert row.values["signer_name"] == "Asha Verma"
    assert row.values["words"] == "Rupees One Thousand Five Hundred only"
    assert row.values["note"] == "Fees once paid are not returned."
    assert (row.values["student_number"], row.student) == (student.number, student)
    logged = StudentLog.objects.of(institute).filter(student=student, action="document")
    assert logged.get().detail == {"kind": "receipt", "number": row.number}


def test_nothing_is_made_before_the_head_names_who_signs(head, desk):
    institute = open_institute((head, ["head"]), (desk, ["front_desk"]))
    with pytest.raises(documents.Refused, match="no_signer"):
        receipt(institute, desk)
    documents.save_settings(
        institute, head, {"signer_name": "Asha", "signer_title": "", "receipt_note": "",
                          "kinds": []},
    )  # fmt: skip
    with pytest.raises(documents.Refused, match="kind_off"):
        receipt(institute, desk)


def test_a_cancelled_receipt_keeps_its_number(institute, desk, head):
    first = receipt(institute, desk)
    documents.cancel(first, head, "Typed the wrong amount")
    second = receipt(institute, desk)
    assert second.number.endswith("/0002")
    first.refresh_from_db()
    assert (first.cancelled, first.reason, first.cancelled_by) == (
        True,
        "Typed the wrong amount",
        head,
    )
    with pytest.raises(documents.Refused, match="already_cancelled"):
        documents.cancel(first, head, "again")
    actions = list(Record.objects.of(institute).values_list("action", "detail"))
    assert ("document_cancelled", {"kind": "receipt", "number": first.number}) in actions


def test_a_deleted_student_leaves_the_receipt(institute, desk, head):
    from setu import students

    student = student_in(institute)["student"]
    row = receipt(institute, desk, student=student)
    students.delete(student, head, "Made by mistake")
    row.refresh_from_db()
    assert row.student is None
    assert row.values["student_name"]


# ── The API ──────────────────────────────────────────────────────────────────────────────────


BODY = {"received_from": "Suresh Shah", "purpose": "Fee", "rupees": 1500, "way": "cash",
        "language": "hi"}  # fmt: skip


def test_the_desk_makes_a_receipt_and_gets_its_pdf(institute, desk):
    client = api(desk)
    made = client.post(inside(institute, "documents/receipts/"), BODY, format="json")
    assert made.status_code == 201, made.json()
    pk = made.json()["id"]
    one = client.get(inside(institute, f"documents/{pk}/")).json()
    assert one["values"]["words"] == "एक हज़ार पाँच सौ रुपये मात्र"
    assert re.fullmatch(r"[2-9A-HJ-NP-Z]{5}-[2-9A-HJ-NP-Z]{5}", one["code"])
    pdf = client.get(inside(institute, f"documents/{pk}.pdf"))
    assert (pdf.status_code, pdf["Content-Type"]) == (200, "application/pdf")
    assert pdf.content.startswith(b"%PDF")


def test_amounts_out_of_range_are_refused(institute, desk):
    client = api(desk)
    for rupees in (0, -1, 10_00_001):
        answer = client.post(inside(institute, "documents/receipts/"), {**BODY, "rupees": rupees},
                             format="json")  # fmt: skip
        assert (answer.status_code, answer.json()) == (400, {"rupees": ["amount"]})


def test_only_a_head_cancels_and_changes_settings(institute, desk, head):
    row = receipt(institute, desk)
    url = inside(institute, f"documents/{row.pk}/cancel/")
    assert api(desk).post(url, {"reason": "x"}, format="json").json() == {"code": "role"}
    assert api(head).post(url, {"reason": "Wrong"}, format="json").json()["cancelled"] is True
    settings_url = inside(institute, "documents/settings/")
    body = {"signer_name": "X", "signer_title": "", "receipt_note": "", "kinds": ["receipt"]}
    assert api(desk).put(settings_url, body, format="json").status_code == 403
    assert api(head).put(settings_url, body, format="json").status_code == 200


def test_teachers_see_no_document(institute, desk):
    teacher = next(p.user for p in institute_people(institute) if "teacher" in p.roles)
    row = receipt(institute, desk)
    client = api(teacher)
    for rest in ("documents/", f"documents/{row.pk}/", f"documents/{row.pk}.pdf",
                 "documents/settings/"):  # fmt: skip
        assert client.get(inside(institute, rest)).json() == {"code": "role"}


def institute_people(institute):
    from setu.models import Person

    return Person.objects.of(institute).select_related("user")


def test_the_list_carries_no_amounts(institute, desk):
    receipt(institute, desk, received_from="Meena's father")
    receipt(institute, desk, received_from="Ravi")
    found = api(desk).get(inside(institute, "documents/"), {"q": "meena"}).json()
    assert [row["name"] for row in found["rows"]] == ["Meena's father"]
    assert set(found) == {"pages", "rows"}
    assert not {"rupees", "amount", "total", "sum"} & set(found["rows"][0])


def test_the_receipt_list_for_excel_is_for_a_head(institute, desk, head):
    receipt(institute, desk, received_from="=SUM(A1)")
    assert api(desk).get(inside(institute, "receipts.csv")).status_code == 403
    made = api(head).get(inside(institute, "receipts.csv"))
    text = made.content.decode("utf-8-sig")
    assert "'=SUM(A1)" in text
    assert Record.objects.of(institute).filter(action="receipts_downloaded").exists()


def test_nothing_adds_receipts_up():
    """R9: no sum over documents in the code of documents, and none in the schema."""
    for name in ("documents.py", "api_documents.py", "words.py"):
        text = (APP / name).read_text(encoding="utf-8")
        for word in ("Sum(", "aggregate(", "annotate(", "sum("):
            assert word not in text, (name, word)
    schema = (APP.parents[2] / "packages/api-client/schema.yml").read_text(encoding="utf-8")
    part = schema[schema.index("DocumentRow:") :][:1500]
    assert "rupees" not in part and "total" not in part


# ── The public check (research R3) ───────────────────────────────────────────────────────────


def test_anybody_can_check_a_paper(institute, desk, head):
    row = receipt(institute, desk)
    client = APIClient()
    typed = documents.shown_code(row.code).lower()
    seen = client.get(f"{CHECK}{typed}/")
    assert seen.status_code == 200
    assert seen.json() == {
        "issuer": institute.name,
        "kind": "receipt",
        "number": row.number,
        "date": row.values["date"],
        "valid": True,
        "cancelled_on": None,
    }
    assert seen["Cache-Control"] == "no-store"
    documents.cancel(row, head, "Wrong")
    again = client.get(f"{CHECK}{row.code}/").json()
    assert (again["valid"], again["cancelled_on"] is not None) == (False, True)


def test_every_unknown_code_gets_the_same_answer(institute, desk):
    row = receipt(institute, desk)
    client = APIClient()
    answers = {(r.status_code, r.content) for r in (
        client.get(f"{CHECK}AAAAA-BBBBB/"),
        client.get(f"{CHECK}{row.code[:-1]}{'3' if row.code.endswith('2') else '2'}/"),
        client.get(f"{CHECK}%3Cscript%3E/"),
    )}  # fmt: skip
    assert answers == {(404, b"{}")}


def test_checks_are_limited_per_address(institute, desk):
    client = APIClient()
    cache.clear()
    codes = [client.get(f"{CHECK}AAAAA-BBBBB/").status_code for _ in range(31)]
    assert codes[:30] == [404] * 30
    assert codes[30] == 429


def test_the_check_shows_no_person(institute, desk):
    row = receipt(institute, desk, received_from="Suresh Shah")
    text = APIClient().get(f"{CHECK}{row.code}/").content.decode()
    assert "Suresh" not in text and "1500" not in text


def test_the_check_answers_for_an_institute_that_is_paused(institute, desk):
    from setu.models import Institute

    row = receipt(institute, desk)
    Institute.objects.filter(pk=institute.pk).update(status="paused")
    assert APIClient().get(f"{CHECK}{row.code}/").json()["valid"] is True


# ── Letters and identity cards (delivery C) ──────────────────────────────────────────────────


def with_kinds(institute, head, *kinds):
    documents.save_settings(
        institute, head, {"signer_name": "Asha Verma", "signer_title": "Head",
                          "receipt_note": "", "kinds": list(kinds)},
    )  # fmt: skip


def test_letters_copy_the_batch_and_count_on_their_own(institute, desk, head):
    with_kinds(institute, head, "admission", "studies")
    student = student_in(institute)["student"]
    admission = documents.make_admission(institute, desk, student, "en")
    studies = documents.make_studies(institute, desk, student, "hi", "  For the school  ")
    assert admission.number.startswith("AL/") and admission.number.endswith("/0001")
    assert studies.number.startswith("SL/") and studies.number.endswith("/0001")
    batch = student.batch
    assert admission.values["batch"] == batch.name
    assert admission.values["days"] == list(batch.days)
    assert admission.values["from"] == documents.joined_on(student).isoformat()
    assert studies.values["purpose"] == "For the school"
    assert StudentLog.objects.of(institute).filter(student=student, action="document").count() == 2


def test_a_letter_needs_its_kind_and_a_batch(institute, desk, head):
    student = student_in(institute)["student"]
    with pytest.raises(documents.Refused, match="kind_off"):
        documents.make_admission(institute, desk, student, "en")
    with_kinds(institute, head, "admission")
    student.batch = None
    student.save(update_fields=["batch"])
    with pytest.raises(documents.Refused, match="no_batch"):
        documents.make_admission(institute, desk, student, "en")


def test_a_new_card_cancels_the_earlier_one(institute, desk):
    student = student_in(institute)["student"]
    first = documents.make_card(institute, desk, student, "en")
    second = documents.make_card(institute, desk, student, "en")
    first.refresh_from_db()
    assert (first.cancelled, first.reason) == (True, "new card")
    assert not second.cancelled
    assert first.values["valid_until"] == documents.end_of_year(documents.today()).isoformat()
    old = APIClient().get(f"{CHECK}{first.code}/").json()
    assert old["valid"] is False


def test_a_card_runs_out(institute, desk, monkeypatch):
    student = student_in(institute)["student"]
    on_day(monkeypatch, date(2027, 6, 1))
    card = documents.make_card(institute, desk, student, "en")
    assert card.values["valid_until"] == "2028-03-31"
    with pytest.raises(documents.Refused, match="valid_until"):
        documents.make_card(institute, desk, student, "en", date(2027, 5, 31))
    on_day(monkeypatch, date(2028, 4, 1))
    cache.clear()
    seen = APIClient().get(f"{CHECK}{card.code}/").json()
    assert (seen["valid"], seen["cancelled_on"]) == (False, None)


def test_the_desk_makes_papers_for_a_student(institute, desk, head):
    with_kinds(institute, head, "admission", "studies", "card")
    student = student_in(institute)["student"]
    client = api(desk)
    for kind, body in [("admission", {}), ("studies", {"purpose": "Bank"}), ("card", {})]:
        made = client.post(
            inside(institute, f"students/{student.pk}/documents/{kind}/"), body, format="json"
        )
        assert made.status_code == 201, (kind, made.json())
        pdf = client.get(inside(institute, f"documents/{made.json()['id']}.pdf"))
        assert (pdf.status_code, pdf["Content-Type"]) == (200, "application/pdf")
    wrong = client.post(
        inside(institute, f"students/{student.pk}/documents/card/"),
        {"valid_until": "2001-01-01"},
        format="json",
    )
    assert (wrong.status_code, wrong.json()["valid_until"]) == (400, ["valid_until"])


def test_the_batch_sheet_gives_every_student_one_card(institute, desk):
    there = student_in(institute)
    client = api(desk)
    url = inside(institute, f"batches/{there['batch'].pk}/cards/")
    for _ in range(2):
        sheet = client.post(url, {"language": "hi"}, format="json")
        assert (sheet.status_code, sheet["Content-Type"]) == (200, "application/pdf")
    live = documents.IssuedDocument.objects.of(institute).filter(kind="card")
    assert live.filter(cancelled_at__isnull=True).count() == 1
    assert live.count() == 2


def test_a_teacher_makes_no_card(institute):
    from setu.models import Person

    there = student_in(institute)
    url = inside(institute, f"batches/{there['batch'].pk}/cards/")
    teacher = Person.objects.of(institute).get(roles__contains=["teacher"]).user
    assert api(teacher).post(url, {"language": "en"}, format="json").status_code == 403
