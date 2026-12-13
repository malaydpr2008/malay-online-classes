"""PDFs of an institute: the registration form and the joining slip (slice 025, research R8), and
its documents (slice 026).

WeasyPrint shapes Hindi and reads HTML. It may open only the files that are handed to it, so a text
somebody typed can't load an address. Import this module where a PDF is made: it loads Pango.
"""

from __future__ import annotations

import io
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

import segno
from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone, translation
from django.utils.formats import date_format
from weasyprint import HTML
from weasyprint.urls import URLFetcher, URLFetcherResponse

from sharing.render import FONTS

from . import addresses, documents, form, student_papers
from .download import phone
from .models import Institute, IssuedDocument, Kind, PagePicture, Student
from .pages import page_of

File = tuple[bytes, str]  # content, type
FONT_FILES = [
    ("Inter", 400, "Inter-Regular.ttf"),
    ("Inter", 700, "Inter-Bold.ttf"),
    ("Noto Sans Devanagari", 400, "NotoSansDevanagari-Regular.ttf"),
    ("Noto Sans Devanagari", 700, "NotoSansDevanagari-Bold.ttf"),
]

WORDS: dict[str, form.Words] = {
    "form_title": ("Registration form", "पंजीकरण फ़ॉर्म"),
    "number": ("Student number", "विद्यार्थी क्रमांक"),
    "phone": ("Phone", "फ़ोन"),
    "course": ("Course", "कोर्स"),
    "photo": ("Photo", "फ़ोटो"),
    "agreed": ("Agreed on the website", "वेबसाइट पर सहमति दी"),
    "place_date": ("Place and date", "स्थान और तारीख़"),
    "signature": (
        "Signature (under 18: parent or guardian)",
        "हस्ताक्षर (18 से कम: माता-पिता या अभिभावक)",
    ),
    "yes": ("Yes", "हाँ"),
    "no": ("No", "नहीं"),
    "slip_title": ("See your batch and times online", "अपना बैच और समय ऑनलाइन देखें"),
    "slip_for": ("This slip is for", "यह पर्ची इनके लिए है"),
    "step1": (
        "Scan this picture with a phone camera. On your phone already? Tap it. Or open:",
        "इस चित्र को फ़ोन के कैमरे से स्कैन करें। पर्ची फ़ोन पर है तो इस पर टैप करें। या यह पता खोलें:",
    ),
    "step2": (
        "Sign in. If you are new, make a free account.",
        "साइन इन करें। नए हैं तो मुफ़्त खाता बनाएँ।",
    ),
    "step3": ("If the website asks for a code, type this one:", "वेबसाइट कोड माँगे, तो यह लिखें:"),
    "once": ("It works once, until", "यह एक बार चलेगा, इस तारीख़ तक:"),
    "keep": (
        "Give this slip only to the student or a parent. If it is lost, ask for a new one: the old "
        "code then stops working.",
        "यह पर्ची केवल विद्यार्थी या माता-पिता को दें। खो जाए तो नई माँगें: पुराना कोड बंद हो जाएगा।",
    ),
    "free": ("The website is free.", "वेबसाइट मुफ़्त है।"),
    # slice 026
    "receipt": ("Receipt", "रसीद"),
    "receipt_no": ("Receipt no.", "रसीद क्र."),
    "date": ("Date", "तारीख़"),
    "received_from": ("Received from", "प्राप्त किया"),
    "student": ("Student", "विद्यार्थी"),
    "purpose": ("For", "किस लिए"),
    "amount": ("Amount", "राशि"),
    "in_words": ("In words", "शब्दों में"),
    "paid_by": ("Paid by", "भुगतान"),
    "reference": ("Reference", "संदर्भ"),
    "sign_here": ("Signature and stamp", "हस्ताक्षर और मुहर"),
    "check": (
        "Is this paper real? Scan the code or open",
        "यह काग़ज़ असली है? कोड स्कैन करें या खोलें",
    ),
    "check_code": ("and type", "और लिखें"),
    "cancelled": ("Cancelled", "रद्द"),
    "way_cash": ("Cash", "नकद"),
    "way_upi": ("UPI", "यूपीआई"),
    "way_cheque": ("Cheque", "चेक"),
    "way_bank": ("Bank transfer", "बैंक ट्रांसफ़र"),
    "way_other": ("Other", "अन्य"),
    "admission": ("Admission letter", "प्रवेश पत्र"),
    "studies": ("Letter: studies here", "पत्र: यहाँ पढ़ाई"),
    "letter_no": ("Letter no.", "पत्र क्र."),
    "concern": ("To whom it may concern", "जिसे भी संबंधित हो"),
    "days": ("Days", "दिन"),
    "time": ("Time", "समय"),
    "room": ("Room", "कमरा"),
    "card": ("Identity card", "पहचान पत्र"),
    "valid_until": ("Valid until", "मान्य"),
    "attendance": ("Attendance", "हाज़िरी"),
    "batch": ("Batch", "बैच"),
    "name": ("Name", "नाम"),
    "present_days": ("Present", "उपस्थित"),
    "legend": (
        "P present · A absent · \u2013 not marked that day",
        "P उपस्थित · A अनुपस्थित · \u2013 उस दिन दर्ज नहीं",
    ),
    "no_days": ("No day was marked in this month.", "इस महीने कोई दिन दर्ज नहीं हुआ।"),
}


class OnlyOurs(URLFetcher):
    """Hands out what it was given, by name, and opens nothing else."""

    def __init__(self, files: Mapping[str, File]) -> None:
        super().__init__(fail_on_errors=True)
        self._ours = {f"setu:{name}": file for name, file in files.items()}

    def fetch(self, url: str, headers: Any = None) -> URLFetcherResponse:
        if url not in self._ours:
            raise ValueError(f"not ours: {url}")
        content, kind = self._ours[url]
        return URLFetcherResponse(url, content, {"Content-Type": kind})


def _document(
    template: str, language: str, context: dict[str, Any], files: Mapping[str, File]
) -> bytes:
    fonts = {name: ((FONTS / name).read_bytes(), "font/ttf") for _, _, name in FONT_FILES}
    n = 1 if language == "hi" else 0
    html = render_to_string(
        template,
        {
            **context,
            "language": language,
            "fonts": FONT_FILES,
            "institute_phone": phone(context["institute"].phone),
            "words": {key: words[n] for key, words in WORDS.items()},
        },
    )
    made: bytes = HTML(string=html, url_fetcher=OnlyOurs({**fonts, **files})).write_pdf()
    return made


def _day(day: date, language: str) -> str:
    with translation.override(language):
        return date_format(day, "j F Y")


def _local(moment: datetime) -> date:
    return timezone.localtime(moment, form.INDIA).date()


def _head(institute: Institute) -> dict[str, str]:
    """The letterhead of the 025 papers: the institute as it is now (research R8)."""
    where = ", ".join(part for part in (institute.address, institute.city) if part)
    return {"name": institute.name, "address": where, "phone": phone(institute.phone)}


# ── The registration form ────────────────────────────────────────────────────────────────────


@dataclass
class Cell:
    label: str
    value: str = ""
    choices: list[str] = field(default_factory=list)  # boxes to tick on an empty form
    wide: bool = False


def _cell(item: form.Item, answers: Mapping[str, Any] | None, language: str) -> Cell:
    n = 1 if language == "hi" else 0
    cell = Cell(item.label[n], wide=item.kind == "long" or item.max >= 200)
    choices = {value: words[n] for value, words in item.choices}
    if item.kind == "yes_no":
        choices = {"yes": WORDS["yes"][n], "no": WORDS["no"][n]}
    if answers is None:
        cell.choices = list(choices.values())
        return cell
    value = answers.get(item.key)
    if isinstance(value, bool):
        value = "yes" if value else "no"
    if item.kind == "date" and value:
        cell.value = _day(date.fromisoformat(str(value)), language)
    else:
        cell.value = choices.get(str(value), str(value)) if value else ""
    return cell


def _rows(cells: Sequence[Cell]) -> list[list[Cell]]:
    """Two beside each other; a wide one has the line for itself."""
    rows: list[list[Cell]] = []
    for cell in cells:
        if cell.wide or not rows or len(rows[-1]) == 2 or rows[-1][0].wide:
            rows.append([cell])
        else:
            rows[-1].append(cell)
    return rows


def registration_form(
    institute: Institute,
    language: str,
    *,
    student: Student | None = None,
    answers: Mapping[str, Any] | None = None,
    photo: bytes | None = None,
) -> bytes:
    """Empty to fill in by hand, or with a student's answers."""
    n = 1 if language == "hi" else 0
    parts = [
        (part.label[n], _rows([_cell(item, answers, language) for item in part.items]))
        for part in form.parts_for(institute)
    ]
    context = {
        "institute": institute,
        "student": student,
        "parts": parts,
        "agreement": form.AGREEMENT[n],
        "agreed_on": _day(_local(student.agreed_at), language)
        if student and student.agreed_at
        else "",
        "photo": photo is not None,
        "letterhead": _head(institute),
    }
    files: dict[str, File] = {"photo": (photo, "image/jpeg")} if photo else {}
    _with_logo(institute, context, files)
    return _document("setu/pdf/form.html", language, context, files)


# ── The joining slip ─────────────────────────────────────────────────────────────────────────


def slip(student: Student, code: str, until: datetime, language: str) -> bytes:
    """`code` as it is shown. The QR, and a tap on it, open the page with the code already typed."""
    page = f"{settings.SITE_URL}{'/hi' if language == 'hi' else ''}{addresses.join()}"
    qr = io.BytesIO()
    segno.make(f"{page}/{code}", error="m").save(qr, kind="svg", border=2, omitsize=True)
    context = {
        "institute": student.institute,
        "student": student,
        "code": code,
        "address": page.partition("://")[2],
        "link": f"{page}/{code}",
        "until": _day(_local(until), language),
        "letterhead": _head(student.institute),
    }
    files: dict[str, File] = {"qr": (qr.getvalue(), "image/svg+xml")}
    _with_logo(student.institute, context, files)
    return _document("setu/pdf/slip.html", language, context, files)


# ── Documents (slice 026) ────────────────────────────────────────────────────────────────────


def logo_of(institute: Institute) -> bytes | None:
    """The logo of the public page, published or not: it is the institute's own (research R8)."""
    page = page_of(institute)
    pk = (page.live or {}).get("logo") or page.draft.get("logo")
    row = PagePicture.objects.of(institute).filter(pk=pk or 0, kind="logo").first()
    return bytes(row.content) if row else None


def _qr(link: str) -> bytes:
    made = io.BytesIO()
    segno.make(link, error="m").save(made, kind="svg", border=2, omitsize=True)
    return made.getvalue()


def file_name(row: IssuedDocument) -> str:
    return f"{row.kind}-{row.number.replace('/', '-')}.pdf"


def _paper(row: IssuedDocument) -> tuple[dict[str, Any], dict[str, File]]:
    """What every paper shares: letterhead, the check by QR, its words."""
    language = row.language
    page = f"{settings.SITE_URL}{'/hi' if language == 'hi' else ''}/check"
    n = 1 if language == "hi" else 0
    values = row.values
    context: dict[str, Any] = {
        "institute": row.institute,
        "doc": row,
        "values": values,
        "day": _day(date.fromisoformat(values["date"]), language),
        "letterhead": {
            "name": values["institute_name"],
            "address": values["institute_address"],
            "phone": phone(values["institute_phone"]),
        },
        "check_address": page.partition("://")[2],
        "check_link": f"{page}/{row.code}",
        "check_code": documents.shown_code(row.code),
        "way": WORDS.get(f"way_{values.get('way', '')}", ("", ""))[n],
        "on_behalf": (f"For {values['institute_name']}", f"{values['institute_name']} की ओर से")[n],
    }
    return context, {"qr": (_qr(f"{page}/{row.code}"), "image/svg+xml")}


def _with_logo(institute: Institute, context: dict[str, Any], files: dict[str, File]) -> None:
    logo = logo_of(institute)
    if logo:
        files["logo"] = (logo, "image/jpeg")
    context["logo"] = logo is not None


def _weekdays(days: Sequence[int], language: str) -> str:
    """1 Monday to 7 Sunday; 1 January 2024 was a Monday."""
    with translation.override(language):
        return ", ".join(date_format(date(2024, 1, day), "l") for day in days)


def _letter(values: Mapping[str, Any], kind: Kind, language: str) -> list[str]:
    """The sentences of a letter, as plain text (the template escapes them)."""
    hindi = language == "hi"
    name, number, course = values["student_name"], values["student_number"], values["course"]
    guardian = values.get("guardian") or ""
    if kind == Kind.ADMISSION:
        start = _day(date.fromisoformat(values["from"]), language)
        if hindi:
            who = f", अभिभावक {guardian}," if guardian else ""
            return [
                f"यह पुष्टि की जाती है कि {name} (विद्यार्थी क्रमांक {number}){who} को {start} से "
                f"{course}, बैच {values['batch']} में प्रवेश दिया गया है।"
            ]
        who = f", whose parent or guardian is {guardian}," if guardian else ""
        return [
            f"This is to confirm that {name} (student number {number}){who} has been admitted to "
            f"{course}, batch {values['batch']}, from {start}."
        ]
    since = _day(date.fromisoformat(values["since"]), language)
    purpose = values.get("purpose") or ""
    if hindi:
        who = f", अभिभावक {guardian}," if guardian else ""
        said = [
            f"प्रमाणित किया जाता है कि {name} (विद्यार्थी क्रमांक {number}){who} {since} से "
            f"{values['institute_name']} में {course} के विद्यार्थी हैं।"
        ]
        return said + ([f"यह पत्र इस काम के लिए दिया गया: {purpose}।"] if purpose else [])
    who = f", whose parent or guardian is {guardian}," if guardian else ""
    said = [
        f"This is to certify that {name} (student number {number}){who} has been a student of "
        f"{values['institute_name']} in {course} since {since}."
    ]
    return said + ([f"This letter is given for: {purpose}."] if purpose else [])


TEMPLATES = {
    Kind.RECEIPT: "setu/pdf/receipt.html",
    Kind.ADMISSION: "setu/pdf/letter.html",
    Kind.STUDIES: "setu/pdf/letter.html",
}


def document(row: IssuedDocument) -> bytes:
    """Drawn again from what was copied in when it was made (research R1)."""
    kind = Kind(row.kind)
    if kind == Kind.CARD:
        return cards([row], sheet=False)
    context, files = _paper(row)
    _with_logo(row.institute, context, files)
    if kind != Kind.RECEIPT:
        values = row.values
        context["title"] = WORDS[kind.value][1 if row.language == "hi" else 0]
        context["sentences"] = _letter(values, kind, row.language)
        if kind == Kind.ADMISSION:
            context["weekdays"] = _weekdays(values["days"], row.language)
    return _document(TEMPLATES[kind], row.language, context, files)


def cards(rows: Sequence[IssuedDocument], *, sheet: bool) -> bytes:
    """Identity cards: one on a page of its size, or a sheet of 10 on A4 to cut (research R7)."""
    first = rows[0]
    language = first.language
    files: dict[str, File] = {}
    shown = []
    for number, row in enumerate(rows):
        context, own = _paper(row)
        files[f"qr{number}"] = own["qr"]
        photo = student_papers.photo_of(row.student) if row.student else None
        if photo:
            files[f"photo{number}"] = (photo, "image/jpeg")
        until = date.fromisoformat(row.values["valid_until"])
        shown.append(
            {
                **context,
                "n": number,
                "photo": photo is not None,
                "until": _day(until, language),
            }
        )
    context = {"institute": first.institute, "cards": shown, "sheet": sheet}
    _with_logo(first.institute, context, files)
    return _document("setu/pdf/card.html", language, context, files)


def attendance_sheet(sheet: Any, year: int, month: int, language: str) -> bytes:
    """A month of one batch on A4 across (slice 026 US3): a column per day of class."""
    institute = sheet.batch.institute
    with translation.override(language):
        title = date_format(date(year, month, 1), "F Y")
    context: dict[str, Any] = {
        "institute": institute,
        "sheet": sheet,
        "title": title,
        "days": [day.day for day in sheet.days],
        "rows": [
            (student, ["" if cell is None else "P" if cell else "A" for cell in cells], present)
            for student, cells, present in sheet.rows
        ],
        "marked": len(sheet.days),
        "letterhead": {
            "name": institute.name,
            "address": institute.address,
            "phone": phone(institute.phone),
        },
    }
    files: dict[str, File] = {}
    logo = logo_of(institute)
    if logo:
        files["logo"] = (logo, "image/jpeg")
    context["logo"] = logo is not None
    return _document("setu/pdf/attendance.html", language, context, files)
