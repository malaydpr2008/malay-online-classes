"""The registration form, defined once (slice 025, research R2): the API checks with it and sends
it out, the website and the printed page draw from it.

`read` turns what somebody typed into the columns and the `details` of a registration or a student.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.utils import timezone

from accounts.models import e164_validator
from accounts.phones import normalize

from .models import FormChoices, Institute
from .models.students import Agreement

Words = tuple[str, str]  # English, Hindi
INDIA = ZoneInfo("Asia/Kolkata")
GROWN_UP = 18
OLDEST = 100
MAX_QUESTIONS = 10
ANSWER_MAX = 300
COLUMNS = ("name", "born", "phone")

# The words are ours until the lawyer has looked (docs/11 part 9). A change of the words gets a new
# version: each agreement says which ones were read.
AGREEMENT_VERSION = "2026-12"
AGREEMENT: Words = (
    "I am a parent or guardian of this student. I agree that the institute keeps and uses these "
    "details to teach the student and to contact us.",
    "मैं इस विद्यार्थी का माता-पिता या अभिभावक हूँ। मैं सहमत हूँ कि संस्थान पढ़ाने और हमसे संपर्क करने के लिए "
    "ये जानकारी रखे और उपयोग करे।",
)


@dataclass(frozen=True)
class Item:
    key: str
    label: Words
    kind: str = "text"  # text, long, date, phone, choice, yes_no
    max: int = 120
    required: bool = False
    choices: tuple[tuple[str, Words], ...] = ()


@dataclass(frozen=True)
class Part:
    key: str
    label: Words
    items: tuple[Item, ...] = field(default_factory=tuple)


def _parent(number: int, label: Words) -> tuple[Item, ...]:
    key = f"parent{number}"
    english, hindi = label
    relations = (
        ("mother", ("Mother", "माता")),
        ("father", ("Father", "पिता")),
        ("guardian", ("Guardian", "अभिभावक")),
    )
    return (
        Item(f"{key}_name", (f"{english}: name", f"{hindi}: नाम")),
        Item(
            f"{key}_relation",
            (f"{english}: relation", f"{hindi}: संबंध"),
            "choice",
            choices=relations,
        ),
        Item(f"{key}_phone", (f"{english}: phone", f"{hindi}: फ़ोन"), "phone"),
    )


PARTS: tuple[Part, ...] = (
    Part(
        "student",
        ("The student", "विद्यार्थी"),
        (
            Item("name", ("Full name", "पूरा नाम"), required=True),
            Item("born", ("Date of birth", "जन्म तिथि"), "date", required=True),
            Item(
                "phone",
                ("Phone number we can call", "फ़ोन नंबर जिस पर हम बात कर सकें"),
                "phone",
                required=True,
            ),
            Item(
                "gender",
                ("Girl or boy", "लड़की या लड़का"),
                "choice",
                choices=(
                    ("girl", ("Girl", "लड़की")),
                    ("boy", ("Boy", "लड़का")),
                    ("other", ("Other", "अन्य")),
                ),
            ),
        ),
    ),
    Part(
        "parents",
        ("Parents", "माता-पिता"),
        (
            *_parent(1, ("Parent or guardian", "माता, पिता या अभिभावक")),
            *_parent(2, ("Second parent", "दूसरे अभिभावक")),
        ),
    ),
    Part(
        "address",
        ("Address", "पता"),
        (
            Item("address", ("House, street, area", "मकान, गली, मोहल्ला"), max=200),
            Item("city", ("City or village", "शहर या गाँव"), max=80),
            Item("pin", ("PIN code", "पिन कोड"), max=10),
        ),
    ),
    Part(
        "school",
        ("School", "स्कूल"),
        (
            Item("school", ("School or college", "स्कूल या कॉलेज")),
            Item("class_now", ("Class now", "अभी कौन सी कक्षा"), max=40),
            Item("board", ("Board", "बोर्ड"), max=60),
            Item("last_marks", ("Marks in the last class", "पिछली कक्षा के अंक"), max=60),
        ),
    ),
    Part(
        "more",
        ("Anything else", "और कुछ"),
        (
            Item(
                "note", ("Anything the institute should know", "संस्थान को कुछ बताना हो"), "long", 500
            ),
        ),
    ),
)
BUILT_IN = {item.key: item for part in PARTS for item in part.items}
# A parent must be reachable for a child, so these stay
ALWAYS = frozenset({"name", "born", "phone", "parent1_name", "parent1_relation", "parent1_phone"})
CAN_HIDE = frozenset(BUILT_IN) - ALWAYS


class Wrong(Exception):
    """What is wrong, by field. The codes are what the website has words for."""

    def __init__(self, errors: Mapping[str, str]) -> None:
        super().__init__(str(dict(errors)))
        self.errors = dict(errors)


# ── What an institute changed ────────────────────────────────────────────────────────────────


def choices_of(institute: Institute) -> FormChoices:
    found = FormChoices.objects.of(institute).first()
    return found or FormChoices(institute=institute)


def _question(row: Mapping[str, Any]) -> Item:
    english = str(row["en"])
    return Item(
        str(row["key"]),
        (english, str(row.get("hi") or english)),
        str(row["kind"]),
        ANSWER_MAX,
        choices=tuple((choice, (choice, choice)) for choice in row.get("choices", [])),
    )


def parts_for(institute: Institute) -> list[Part]:
    """The form as this institute uses it."""
    row = choices_of(institute)
    shown = []
    for part in PARTS:
        items = tuple(item for item in part.items if item.key not in row.hidden)
        if items:
            shown.append(Part(part.key, part.label, items))
    if row.questions:
        own = tuple(_question(question) for question in row.questions)
        shown.append(Part("own", ("Questions of the institute", "संस्थान के प्रश्न"), own))
    return shown


def described(institute: Institute) -> list[dict[str, Any]]:
    return as_sent(parts_for(institute))


def as_sent(parts: Iterable[Part]) -> list[dict[str, Any]]:
    """The form as it travels, with both languages."""

    def words(label: Words) -> dict[str, str]:
        return {"en": label[0], "hi": label[1]}

    return [
        {
            "key": part.key,
            "label": words(part.label),
            "items": [
                {
                    "key": item.key,
                    "label": words(item.label),
                    "kind": item.kind,
                    "max": item.max,
                    "required": item.required,
                    "choices": [{"value": v, "label": words(w)} for v, w in item.choices],
                }
                for item in part.items
            ],
        }
        for part in parts
    ]


# ── What somebody typed ──────────────────────────────────────────────────────────────────────


def today() -> date:
    return timezone.now().astimezone(INDIA).date()


def age(born: date, on: date) -> int:
    return on.year - born.year - ((on.month, on.day) < (born.month, born.day))


def _phone(typed: str) -> str:
    number = normalize(typed)
    e164_validator(number)
    return number


def _value(item: Item, typed: Any) -> Any:
    """The value as it is kept; `ValueError` with the code when it can't be."""
    if item.kind == "yes_no":
        if typed in (None, ""):
            return ""
        if not isinstance(typed, bool):
            raise ValueError("choice")
        return typed
    text = re.sub(r"[ \t]+", " ", str(typed if typed is not None else "")).strip()
    if not text:
        return ""
    if len(text) > item.max:
        raise ValueError("too_long")
    if item.kind == "choice" and text not in dict(item.choices):
        raise ValueError("choice")
    if item.kind == "phone":
        try:
            return _phone(text)
        except ValidationError:
            raise ValueError("phone") from None
    if item.kind == "date":
        try:
            day = datetime.strptime(text, "%Y-%m-%d").date()
        except ValueError:
            raise ValueError("date") from None
        if day > today() or age(day, today()) > OLDEST:
            raise ValueError("date")
        return day
    return text


@dataclass
class Answers:
    name: str
    born: date
    phone: str
    details: dict[str, Any]
    agreed: dict[str, Any]  # the agreement's columns, empty for a grown-up

    def columns(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "born": self.born,
            "phone": self.phone,
            "details": self.details,
            **self.agreed,
        }


NOT_AGREED: dict[str, Any] = {"agreed_version": "", "agreed_name": "", "agreed_at": None}


def read(
    institute: Institute,
    typed: Mapping[str, Any],
    *,
    agreed: bool,
    before: Agreement | None = None,
) -> Answers:
    """Everything checked at once, so the page can show all that is wrong. `agreed`: the tick;
    `before`: the row that is corrected, whose agreement stays unless a new one is given."""
    values: dict[str, Any] = {}
    errors: dict[str, str] = {}
    for item in (item for part in parts_for(institute) for item in part.items):
        try:
            value = _value(item, typed.get(item.key))
        except ValueError as error:
            errors[item.key] = str(error)
            continue
        if value == "" and item.required:
            errors[item.key] = "required"
        elif value != "":
            values[item.key] = value
    given = before is not None and before.agreed_at is not None
    agreement = {key: getattr(before, key) if given else NOT_AGREED[key] for key in NOT_AGREED}
    born = values.get("born")
    if born is not None and age(born, today()) < GROWN_UP:
        if "parent1_name" not in values:
            errors.setdefault("parent1_name", "required")
        if agreed:
            agreement = {
                "agreed_version": AGREEMENT_VERSION,
                "agreed_name": values.get("parent1_name", ""),
                "agreed_at": timezone.now(),
            }
        elif not given:
            errors["agreed"] = "agreement"
    if errors:
        raise Wrong(errors)
    details = {key: value for key, value in values.items() if key not in COLUMNS}
    return Answers(values["name"], values["born"], values["phone"], details, agreement)


# ── An institute changes its form ────────────────────────────────────────────────────────────


def clean_questions(rows: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Own questions, with keys that stay the same while a question stays."""
    found: list[dict[str, Any]] = []
    rows = list(rows)
    if len(rows) > MAX_QUESTIONS:
        raise Wrong({"questions": "too_many"})
    used = {str(row.get("key") or "") for row in rows}
    free = (f"own{n}" for n in range(1, 1000) if f"own{n}" not in used)
    for row in rows:
        key = str(row.get("key") or "")
        if not re.fullmatch(r"own\d{1,3}", key) or any(key == other["key"] for other in found):
            key = next(free)
        options = [str(choice).strip()[:80] for choice in row.get("choices") or []]
        options = list(dict.fromkeys(option for option in options if option))
        if row["kind"] == "choice" and len(options) < 2:
            raise Wrong({"questions": "choices"})
        found.append(
            {
                "key": key,
                "en": row["en"],
                "hi": row.get("hi") or "",
                "kind": row["kind"],
                "choices": options if row["kind"] == "choice" else [],
            }
        )
    return found
