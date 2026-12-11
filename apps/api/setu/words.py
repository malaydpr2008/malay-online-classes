"""Amounts in words for receipts, counted the Indian way (slice 026, research R4).

Whole rupees from 1 to 10,00,000. Hindi words under 100 aren't regular, so they are a table.
"""

from __future__ import annotations

LOWEST = 1
HIGHEST = 10_00_000

_ONES = (
    "Zero One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen Fourteen "
    "Fifteen Sixteen Seventeen Eighteen Nineteen"
)
_TENS = "_ _ Twenty Thirty Forty Fifty Sixty Seventy Eighty Ninety"

_HINDI = (
    "शून्य एक दो तीन चार पाँच छह सात आठ नौ "
    "दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस "
    "बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस "
    "तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस "
    "चालीस इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास "
    "पचास इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ "
    "साठ इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर "
    "सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उन्यासी "
    "अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी "
    "नब्बे इक्यानवे बानवे तिरानवे चौरानवे पंचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे"
)
ONES, TENS, HINDI = _ONES.split(), _TENS.split(), _HINDI.split()

# (size, English, Hindi), largest first
PLACES = ((1_00_000, "Lakh", "लाख"), (1_000, "Thousand", "हज़ार"), (100, "Hundred", "सौ"))


def _english_under_100(n: int) -> str:
    if n < 20:
        return ONES[n]
    tens, ones = divmod(n, 10)
    return TENS[tens] + (f" {ONES[ones]}" if ones else "")


def _parts(rupees: int, hindi: bool) -> list[str]:
    said: list[str] = []
    rest = rupees
    for size, english, hindi_word in PLACES:
        count, rest = divmod(rest, size)
        if count:
            said.append(HINDI[count] if hindi else _english_under_100(count))
            said.append(hindi_word if hindi else english)
    if rest:
        said.append(HINDI[rest] if hindi else _english_under_100(rest))
    return said


def in_words(rupees: int, language: str) -> str:
    """`Rupees One Lakh Twenty Thousand only`, `एक लाख बीस हज़ार रुपये मात्र`."""
    if not LOWEST <= rupees <= HIGHEST:
        raise ValueError(f"not an amount for a receipt: {rupees}")
    if language == "hi":
        return " ".join([*_parts(rupees, hindi=True), "रुपया" if rupees == 1 else "रुपये", "मात्र"])
    return " ".join(["Rupees", *_parts(rupees, hindi=False), "only"])


def in_figures(rupees: int) -> str:
    """`₹1,20,500`: commas the Indian way."""
    text = str(rupees)
    if len(text) <= 3:
        return f"₹{text}"
    head, last = text[:-3], text[-3:]
    groups: list[str] = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    groups.insert(0, head)
    return f"₹{','.join(groups)},{last}"
