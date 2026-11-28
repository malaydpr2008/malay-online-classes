"""The owner's facts about Shreeji Tutorials (docs/07 § The institute; research R9).

Real facts given by the owner, not invented claims, so production carries them too: `seed_cms`
(dev/CI) and `setup_site` (production, through `seed_cms`) both call these functions. Every
function is idempotent and keeps what an Editor has changed. No photos: the owner sends them later.
"""

from __future__ import annotations

import datetime
from typing import Any

from django.db import transaction
from wagtail.models import Locale

from cms.models import HomePage
from cms.paths import DEFAULT_LANGUAGE

from .models import INSTITUTE_SLUG, InstitutePage, PartnerInstitute

PARTNER: dict[str, Any] = {
    "whatsapp": "919468739118",
    "phone": "",  # not given yet; the footer shows "Call" only when set
    "opens_at": datetime.time(10),
    "closes_at": datetime.time(20),
    "open_days": [],  # days to confirm (docs/07): the footer then shows the times only
    "en": {
        "name": "Shreeji Tutorials",
        "address": "BM70, Brahmsthali, New Colony, Dungarpur, Rajasthan",
        "whatsapp_message": "Hello Shreeji Tutorials, I would like to know about your classes.",
    },
    # first draft for the owner to review (the Hindi spelling of the name is still open, docs/07)
    "hi": {
        "name": "श्रीजी ट्यूटोरियल्स",
        "address": "बीएम70, ब्रह्मस्थली, न्यू कॉलोनी, डूंगरपुर, राजस्थान",
        "whatsapp_message": "नमस्ते श्रीजी ट्यूटोरियल्स, कृपया अपनी कक्षाओं के बारे में बताइए।",
    },
}

TEACHERS: list[dict[str, Any]] = [
    {
        "name": "Padmja Dixit",
        "en": {"title": "English · Class 9 to 12 and college"},
        "hi": {"title": "अंग्रेज़ी · कक्षा 9 से 12 और कॉलेज"},
    },
    {
        "name": "Malay Dixit",
        "en": {"title": "Art, animation and game development"},
        "hi": {"title": "कला, एनिमेशन और गेम डेवलपमेंट"},
    },
]

PAGE_TITLE = "Shreeji Tutorials"

# The home band (contracts/home-composition.md § Band content)
BAND: dict[str, dict[str, Any]] = {
    "en": {
        "eyebrow": "Our partner institute",
        "title": "Shreeji Tutorials",
        "subtitle": (
            "English, art, animation and game development, taught in person in Dungarpur, "
            "Rajasthan."
        ),
        "stats": [(25, "", "years of teaching"), (1000, "+", "students taught"),
                  (100, "%", "results so far")],
        "batches": "New batches from April 2027",
        "see": "See Shreeji Tutorials",
        "whatsapp": "WhatsApp us",
    },
    "hi": {
        "eyebrow": "हमारा सहयोगी संस्थान",
        "title": "श्रीजी ट्यूटोरियल्स",
        "subtitle": (
            "अंग्रेज़ी, कला, एनिमेशन और गेम डेवलपमेंट: डूंगरपुर, राजस्थान में आमने-सामने कक्षाएँ।"
        ),
        "stats": [(25, "", "वर्षों का अध्यापन"), (1000, "+", "विद्यार्थियों को पढ़ाया"),
                  (100, "%", "अब तक का परिणाम")],
        "batches": "नए बैच अप्रैल 2027 से",
        "see": "श्रीजी ट्यूटोरियल्स देखें",
        "whatsapp": "WhatsApp पर संदेश भेजें",
    },
}  # fmt: skip


def _other_locales() -> Any:
    return Locale.objects.exclude(language_code=DEFAULT_LANGUAGE)


def _translate(source: Any, locale: Locale, fields: dict[str, Any]) -> None:
    """A translation sharing the source's translation key; an existing one is left alone."""
    if source.get_translation_or_none(locale) is not None:
        return
    translation = source.copy_for_translation(locale)
    for name, value in fields.items():
        setattr(translation, name, value)
    translation.save()


@transaction.atomic
def ensure_partner() -> PartnerInstitute:
    """The English partner record plus its translations (created once, never overwritten)."""
    english = Locale.objects.get(language_code=DEFAULT_LANGUAGE)
    shared = {key: PARTNER[key] for key in ("whatsapp", "phone", "opens_at", "closes_at")}
    record, _ = PartnerInstitute.objects.get_or_create(
        locale=english,
        defaults={**shared, "open_days": list(PARTNER["open_days"]), **PARTNER["en"]},
    )
    for locale in _other_locales():
        texts = PARTNER.get(locale.language_code)
        if texts:
            _translate(record, locale, texts)
    return record


@transaction.atomic
def ensure_teachers() -> list[Any]:
    """The two teachers as English Instructor snippets (plus translations), in band order."""
    from courses.models import Instructor

    english = Locale.objects.get(language_code=DEFAULT_LANGUAGE)
    people = []
    for teacher in TEACHERS:
        person = Instructor.objects.filter(locale=english, name=teacher["name"]).first()
        if person is None:
            person = Instructor.objects.create(
                locale=english, name=teacher["name"], **teacher["en"]
            )
        for locale in _other_locales():
            texts = teacher.get(locale.language_code)
            if texts:
                _translate(person, locale, texts)
        people.append(person)
    return people


@transaction.atomic
def ensure_institute_page() -> InstitutePage:
    """The English `/institute` page as a draft: links to it stay hidden until it is published.

    Never published here (slice 017 fills it, an Editor publishes it).
    """
    page = InstitutePage.objects.filter(locale__language_code=DEFAULT_LANGUAGE).first()
    if page is None:
        home = HomePage.objects.get(locale__language_code=DEFAULT_LANGUAGE)
        page = InstitutePage(title=PAGE_TITLE, slug=INSTITUTE_SLUG, live=False)
        home.add_child(instance=page)
        page.save_revision()
    return page
