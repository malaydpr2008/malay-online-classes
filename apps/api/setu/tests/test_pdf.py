"""The PDFs as a person sees them: Hindi is shaped, and every box has its place (research R8)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pypdfium2
import pytest
from PIL import Image, ImageChops, ImageStat

from setu import form, pdf
from setu.models import Student

from .conftest import CHILD, answers, open_institute, photo, student_in

pytestmark = pytest.mark.django_db
PICTURES = Path(__file__).resolve().parent / "pictures"
DAY = datetime(2027, 3, 1, 6, 30, tzinfo=UTC)


@pytest.fixture
def student() -> Student:
    """Always the same words, so the picture is always the same."""
    there = student_in(open_institute(name="श्रीजी ट्यूटोरियल्स"))
    student: Student = there["student"]
    student.number, student.name, student.agreed_at = "2027-0001", "मीना शर्मा", DAY
    return student


def drawn(content: bytes) -> list[Image.Image]:
    return [page.render(scale=1.2).to_pil().convert("L") for page in pypdfium2.PdfDocument(content)]


def compare(name: str, made: Image.Image) -> None:
    """After a deliberate change, look at `<name>-now.png` and keep it as `<name>.png`."""
    known = PICTURES / f"{name}.png"
    if known.exists():
        picture = Image.open(known).convert("L")
        far = ImageStat.Stat(ImageChops.difference(made, picture)).mean[0]
        if picture.size == made.size and far < 1.0:
            return
    PICTURES.mkdir(exist_ok=True)
    made.save(PICTURES / f"{name}-now.png", optimize=True)
    pytest.fail(f"{name} looks different from its picture: see {name}-now.png")


@pytest.mark.parametrize("language", ["en", "hi"])
def test_the_slip(student, language, settings):
    settings.SITE_URL = "https://malayonlineclasses.in"
    pages = drawn(pdf.slip(student, "ABCD-2345", DAY, language))
    assert len(pages) == 1
    compare(f"slip-{language}", pages[0])


@pytest.mark.parametrize("language", ["en", "hi"])
def test_the_empty_form(student, language):
    pages = drawn(pdf.registration_form(student.institute, language))
    assert len(pages) <= 2
    compare(f"empty-{language}", pages[0])


@pytest.mark.parametrize("language", ["en", "hi"])
def test_the_filled_form(student, language):
    typed: dict[str, Any] = {**CHILD, "city": "डूंगरपुर", "parent1_name": "सुरेश शर्मा"}
    content = pdf.registration_form(
        student.institute, language, student=student, answers=typed, photo=photo((300, 360)).read()
    )
    compare(f"filled-{language}", drawn(content)[0])


def test_own_questions_and_long_answers_fit(student):
    given = answers(student.institute, address="A very long address, " * 9)
    typed = {"name": given.name, **given.details}
    pages = pypdfium2.PdfDocument(
        pdf.registration_form(student.institute, "en", student=student, answers=typed)
    )
    text = " ".join(page.get_textpage().get_text_range() for page in pages)
    assert " ".join(text.split()).count("A very long address") == 9


def test_a_typed_text_opens_nothing(student):
    evil = '<img src="file:///etc/passwd"><link rel="stylesheet" href="https://example.com/a.css">'
    student.institute.name = evil
    content = pdf.slip(student, "ABCD-2345", DAY, "en")
    assert "etc/passwd" in drawn_text(content)  # shown as it was typed
    fetcher = pdf.OnlyOurs({"qr": (b"", "image/svg+xml")})
    for address in ("file:///etc/passwd", "https://example.com/", "http://127.0.0.1:8000/", "qr"):
        with pytest.raises(ValueError, match="not ours"):
            fetcher.fetch(address)


def test_a_tap_on_the_slip_opens_the_page_with_the_code(student, settings):
    settings.SITE_URL = "https://malayonlineclasses.in"
    page = pypdfium2.PdfDocument(pdf.slip(student, "ABCD-2345", DAY, "hi"))[0]
    assert pypdfium2.raw.FPDFPage_GetAnnotCount(page) >= 2  # the picture and the address


def drawn_text(content: bytes) -> str:
    return "".join(p.get_textpage().get_text_range() for p in pypdfium2.PdfDocument(content))


def test_every_choice_of_the_form_is_on_the_empty_one(student):
    text = drawn_text(pdf.registration_form(student.institute, "en"))
    for part in form.PARTS:
        assert part.label[0] in text


# ── Documents (slice 026) ────────────────────────────────────────────────────────────────────


def a_paper(student: Student, language: str, *, cancelled: bool = False) -> Any:
    """A receipt with fixed number, code and date, so the picture is always the same."""
    from setu import documents

    institute = student.institute
    settings_row = {"signer_name": "आशा वर्मा", "signer_title": "प्रधान", "receipt_note": "",
                    "kinds": ["receipt"]}  # fmt: skip
    documents.save_settings(institute, make_head(), settings_row)
    row = documents.make_receipt(
        institute,
        make_head(),
        received_from="सुरेश शर्मा",
        purpose="अप्रैल 2027 की फ़ीस" if language == "hi" else "Fee for April 2027",
        rupees=12_500,
        way="upi",
        reference="412345678901",
        language=language,
        student=student,
    )
    row.number, row.code = "2027-28/0001", "ABCDE23456"
    row.values = {**row.values, "date": "2027-04-01", "student_number": "2027-0001",
                  "student_name": "मीना शर्मा"}  # fmt: skip
    if cancelled:
        row.cancelled_at = DAY
    return row


def make_head() -> Any:
    from .conftest import make

    return make("Head")


@pytest.mark.parametrize("language", ["en", "hi"])
def test_the_receipt(student, language, settings):
    settings.SITE_URL = "https://malayonlineclasses.in"
    pages = drawn(pdf.document(a_paper(student, language)))
    assert len(pages) == 1
    compare(f"receipt-{language}", pages[0])


def test_a_cancelled_receipt_says_so(student, settings):
    settings.SITE_URL = "https://malayonlineclasses.in"
    content = pdf.document(a_paper(student, "en", cancelled=True))
    text = pypdfium2.PdfDocument(content)[0].get_textpage().get_text_range()
    assert "Cancelled" in text
    assert "ABCDE-23456" in text and "malayonlineclasses.in/check" in text


def fixed(row: Any, number: str, values: dict[str, Any]) -> Any:
    """Number, code, date and the student's words fixed, so the picture is always the same."""
    row.number, row.code = number, "ABCDE23456"
    row.values = {**row.values, "date": "2027-04-01", "student_number": "2027-0001",
                  "student_name": "मीना शर्मा", **values}  # fmt: skip
    return row


def ready_for_letters(student: Student) -> Any:
    from setu import documents

    head = make_head()
    kinds = {"signer_name": "आशा वर्मा", "signer_title": "प्रधान", "receipt_note": "",
             "kinds": ["admission", "studies", "card"]}  # fmt: skip
    documents.save_settings(student.institute, head, kinds)
    return head


@pytest.mark.parametrize("language", ["en", "hi"])
def test_the_letters(student, language, settings):
    from setu import documents

    settings.SITE_URL = "https://malayonlineclasses.in"
    head = ready_for_letters(student)
    admission = documents.make_admission(student.institute, head, student, language)
    studies = documents.make_studies(student.institute, head, student, language, "School")
    for name, row, values in [
        ("admission", admission, {"from": "2027-04-01", "guardian": "सुरेश शर्मा"}),
        ("studies", studies, {"since": "2027-04-01", "guardian": "सुरेश शर्मा"}),
    ]:
        number = f"{'AL' if name == 'admission' else 'SL'}/2027-28/0001"
        pages = drawn(pdf.document(fixed(row, number, values)))
        assert len(pages) == 1
        compare(f"{name}-{language}", pages[0])


@pytest.mark.parametrize("language", ["en", "hi"])
def test_the_card(student, language, settings):
    from setu import documents

    settings.SITE_URL = "https://malayonlineclasses.in"
    head = ready_for_letters(student)
    row = documents.make_card(student.institute, head, student, language)
    pages = drawn(pdf.document(fixed(row, "ID/2027-28/0001", {"valid_until": "2028-03-31"})))
    assert len(pages) == 1
    compare(f"card-{language}", pages[0])


def test_ten_cards_fit_on_one_sheet(student, settings):
    from setu import documents

    settings.SITE_URL = "https://malayonlineclasses.in"
    head = ready_for_letters(student)
    rows = [
        fixed(documents.make_card(student.institute, head, student, "en"), f"ID/{n}", {})
        for n in range(10)
    ]
    assert len(drawn(pdf.cards(rows, sheet=True))) == 1
    assert len(drawn(pdf.cards([*rows, rows[0]], sheet=True))) == 2
