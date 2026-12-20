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

from cms.blocks.common import OUTLINE, SOLID
from cms.models import HomePage
from cms.paths import DEFAULT_LANGUAGE
from core.translations import translate_copy

from .models import (
    GALLERY_SLUG,
    INSTITUTE_SLUG,
    InstituteGalleryPage,
    InstitutePage,
    PartnerInstitute,
)

PARTNER: dict[str, Any] = {
    "whatsapp": "919468739118",
    "phone": "+91 94687 39118",  # the WhatsApp number also takes calls (owner, 2026-12-04)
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

# The five programs (docs/07 § Programs): labels for student work and its filter (017 data-model).
# Slice 011 turns them into Program records and keeps these keys as slugs.
INSTITUTE_PROGRAMS: dict[str, dict[str, str]] = {
    "school-english": {"en": "School English", "hi": "स्कूल अंग्रेज़ी"},
    "college-english": {"en": "College English", "hi": "कॉलेज अंग्रेज़ी"},
    "art": {"en": "Sketching, painting and colour theory", "hi": "स्केचिंग, पेंटिंग और रंग सिद्धांत"},
    "animation": {"en": "Basic animation", "hi": "बेसिक एनिमेशन"},
    "game-dev": {"en": "Game development", "hi": "गेम डेवलपमेंट"},
}


def program_label(key: str | None, language: str) -> str | None:
    labels = INSTITUTE_PROGRAMS.get(key or "")
    if labels is None:
        return None
    return labels.get(language) or labels["en"]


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
        "batches": "नए बैच अप्रैल 2027 से शुरू होंगे",
        "see": "श्रीजी ट्यूटोरियल्स देखें",
        "whatsapp": "WhatsApp पर संदेश भेजें",
    },
}  # fmt: skip


PHONE = PARTNER["phone"]

# The `/institute` default composition (017 contracts/institute-composition.md). Only docs/07 facts:
# `test_composition` holds every text against an allow-list. Hindi: a draft for the owner's review.
INSTITUTE_PAGE: dict[str, dict[str, Any]] = {
    "en": {
        "title": "Shreeji Tutorials",
        "seo_title": "Shreeji Tutorials, Dungarpur: English, art and game development classes",
        "search_description": (
            "Our partner institute in Dungarpur, Rajasthan: English for Class 9 to 12 and college, "
            "and art, animation and game development. New batches from April 2027."
        ),
        "eyebrow": "Our partner institute",
        "subtitle": (
            "English, art, animation and game development, taught in person in Dungarpur, "
            "Rajasthan. New batches from April 2027."
        ),
        "whatsapp": "WhatsApp us",
        "call": "Call",
        "teachers": "Our teachers",
        "programs": "Programs",
        "programs_intro": (
            "Classes start from April 2027. Ask us on WhatsApp for timings and fees."
        ),
        "ask": "Ask on WhatsApp",
        "english": "English",
        "english_items": [
            ("School English",
             "Padmja Dixit · Class 9 to 12 · English compulsory and English literature"),
            ("College English",
             "Padmja Dixit · College students · English compulsory and English literature"),
        ],
        "art": "Art, Animation and Game Development",
        "art_items": [
            ("Sketching, painting and colour theory", "Malay Dixit"),
            ("Basic animation", "Malay Dixit"),
            ("Game development", "Malay Dixit · The full pipeline, from idea to a playable game"),
        ],
        "testimonials": "What students and parents say",
        "gallery": "Gallery",
        "batches": "New batches from April 2027",
        "batches_body": "Message us to ask about a place in a batch.",
        "faq_heading": "Questions parents ask",
        "faq": [
            ("Where is Shreeji Tutorials?",
             "BM70, Brahmsthali, New Colony, Dungarpur, Rajasthan. “Get directions” below opens it "
             "in Maps."),
            ("What do you teach?",
             "English compulsory and English literature for Class 9 to 12 and college, with Padmja "
             "Dixit; sketching, painting, colour theory, basic animation and game development, "
             "with Malay Dixit."),
            ("When do new batches start?", "From April 2027."),
            ("How do I ask about timings and fees?",
             f"Message us on WhatsApp or call {PHONE}."),
            ("Are the classes online?",
             "No, classes are in person in Dungarpur. The free online courses are on this "
             "website."),
        ],
        "gallery_title": "Gallery",
    },
    "hi": {
        "title": "श्रीजी ट्यूटोरियल्स",
        "seo_title": "श्रीजी ट्यूटोरियल्स, डूंगरपुर: अंग्रेज़ी, कला और गेम डेवलपमेंट की कक्षाएँ",
        "search_description": (
            "डूंगरपुर, राजस्थान में हमारा सहयोगी संस्थान: कक्षा 9 से 12 और कॉलेज के लिए अंग्रेज़ी, "
            "और कला, एनिमेशन और गेम डेवलपमेंट। नए बैच अप्रैल 2027 से शुरू होंगे।"
        ),
        "eyebrow": "हमारा सहयोगी संस्थान",
        "subtitle": (
            "अंग्रेज़ी, कला, एनिमेशन और गेम डेवलपमेंट: डूंगरपुर, राजस्थान में आमने-सामने कक्षाएँ। "
            "नए बैच अप्रैल 2027 से शुरू होंगे।"
        ),
        "whatsapp": "WhatsApp पर संदेश भेजें",
        "call": "कॉल करें",
        "teachers": "हमारे शिक्षक",
        "programs": "कोर्स",
        "programs_intro": "कक्षाएँ अप्रैल 2027 से। समय और फ़ीस के लिए WhatsApp पर पूछें।",
        "ask": "WhatsApp पर पूछें",
        "english": "अंग्रेज़ी",
        "english_items": [
            ("स्कूल अंग्रेज़ी", "Padmja Dixit · कक्षा 9 से 12 · अनिवार्य अंग्रेज़ी और अंग्रेज़ी साहित्य"),
            ("कॉलेज अंग्रेज़ी",
             "Padmja Dixit · कॉलेज के विद्यार्थी · अनिवार्य अंग्रेज़ी और अंग्रेज़ी साहित्य"),
        ],
        "art": "कला, एनिमेशन और गेम डेवलपमेंट",
        "art_items": [
            ("स्केचिंग, पेंटिंग और रंग सिद्धांत", "Malay Dixit"),
            ("बेसिक एनिमेशन", "Malay Dixit"),
            ("गेम डेवलपमेंट", "Malay Dixit · आइडिया से खेलने लायक गेम तक, पूरी प्रक्रिया"),
        ],
        "testimonials": "विद्यार्थी और अभिभावक क्या कहते हैं",
        "gallery": "गैलरी",
        "batches": "नए बैच अप्रैल 2027 से शुरू होंगे",
        "batches_body": "बैच में जगह के बारे में पूछने के लिए हमें संदेश भेजें।",
        "faq_heading": "अभिभावकों के सवाल",
        "faq": [
            ("श्रीजी ट्यूटोरियल्स कहाँ है?",
             "बीएम70, ब्रह्मस्थली, न्यू कॉलोनी, डूंगरपुर, राजस्थान। नीचे “रास्ता देखें” से मैप में खोलें।"),
            ("आप क्या पढ़ाते हैं?",
             "Padmja Dixit के साथ कक्षा 9 से 12 और कॉलेज के लिए अनिवार्य अंग्रेज़ी और अंग्रेज़ी साहित्य; "
             "Malay Dixit के साथ स्केचिंग, पेंटिंग, रंग सिद्धांत, बेसिक एनिमेशन और गेम डेवलपमेंट।"),
            ("नए बैच कब शुरू होंगे?", "अप्रैल 2027 से।"),
            ("समय और फ़ीस के बारे में कैसे पूछें?",
             f"WhatsApp पर संदेश भेजें या {PHONE} पर कॉल करें।"),
            ("क्या कक्षाएँ ऑनलाइन हैं?",
             "नहीं, कक्षाएँ डूंगरपुर में आमने-सामने होती हैं। मुफ़्त ऑनलाइन कोर्स इसी वेबसाइट पर हैं।"),
        ],
        "gallery_title": "गैलरी",
    },
}  # fmt: skip

ENGLISH_ICONS = ["languages", "graduation-cap"]
ART_ICONS = ["pencil", "video", "rocket"]


def institute_body(language: str, teachers: list[int]) -> list[dict[str, Any]]:
    """The default `/institute` body in `language` (contracts/institute-composition.md).

    `teachers` are the English Instructor ids (the API localises them).
    """
    from cms.seed_content import NO_IMAGE, call_link, options, whatsapp_link

    t = INSTITUTE_PAGE[language]
    stats = BAND[language]["stats"]

    def programs(heading: str, items: list[tuple[str, str]], icons: list[str], columns: str,
                 spacing: str) -> dict[str, Any]:  # fmt: skip
        """A group of program cards under an h3 heading, one level below "Programs"."""
        return {
            "type": "feature_grid",
            "value": {
                "heading": heading,
                "heading_level": "h3",
                "columns": columns,
                "style": "icon",
                "items": [
                    {
                        "icon": icon,
                        "image": NO_IMAGE,
                        "title": title,
                        "body": body,
                        "link": whatsapp_link(t["ask"]),
                    }
                    for (title, body), icon in zip(items, icons, strict=True)
                ],
                "options": options(spacing=spacing),
            },
        }

    return [
        {
            "type": "hero",
            "value": {
                "variant": "gradient-mesh",
                "eyebrow": t["eyebrow"],
                "title": t["title"],
                "subtitle": t["subtitle"],
                "primary_cta": {"link": whatsapp_link(t["whatsapp"]), **SOLID},
                "secondary_cta": {"link": call_link(t["call"]), **OUTLINE},
                "image": NO_IMAGE,
                "options": options(spacing="lg"),
            },
        },
        {
            "type": "stats",
            "value": {
                "heading": "",
                "items": [
                    {"value": value, "prefix": "", "suffix": suffix, "label": label}
                    for value, suffix, label in stats
                ],
                "options": options(theme="muted", spacing="md"),
            },
        },
        {
            "type": "instructor_spotlight",
            "value": {
                "variant": "grid",
                "heading": t["teachers"],
                "source": "chosen",
                "instructors": teachers,
                "options": options(spacing="md"),
            },
        },
        {
            "type": "heading",
            "value": {
                "eyebrow": "",
                "title": t["programs"],
                "subtitle": t["programs_intro"],
                "align": "start",
                "level": "h2",
                "options": options(spacing="sm"),
            },
        },
        programs(t["english"], t["english_items"], ENGLISH_ICONS, "2", "sm"),
        programs(t["art"], t["art_items"], ART_ICONS, "3", "md"),
        # renders nothing until an Editor chooses testimonials (never invented)
        {
            "type": "testimonials",
            "value": {
                "variant": "carousel",
                "heading": t["testimonials"],
                "source": "manual",
                "count": 6,
                "items": [],
                "options": options(theme="muted", spacing="md"),
            },
        },
        # renders nothing until the gallery page is live with photos or films
        {
            "type": "institute_gallery",
            "value": {"heading": t["gallery"], "count": 6, "options": options(spacing="md")},
        },
        {
            "type": "cta_banner",
            "value": {
                "variant": "simple",
                "title": t["batches"],
                "body": t["batches_body"],
                "buttons": [{"link": whatsapp_link(t["whatsapp"]), **SOLID}],
                "image": NO_IMAGE,
                "options": options(theme="accent", spacing="md"),
            },
        },
        {
            "type": "faq",
            "value": {
                "heading": t["faq_heading"],
                "items": [{"question": q, "answer": f"<p>{a}</p>"} for q, a in t["faq"]],
                "faq_schema": True,
                "options": options(width="narrow", spacing="md"),
            },
        },
        {
            "type": "contact_map",
            "value": {
                "heading": "",
                "show_hours": True,
                "show_directions": True,
                "options": options(theme="muted", spacing="lg"),
            },
        },
    ]


def _other_locales() -> Any:
    return Locale.objects.exclude(language_code=DEFAULT_LANGUAGE)


def _translate(source: Any, locale: Locale, fields: dict[str, Any]) -> None:
    """A translation sharing the source's translation key; one someone translated is left alone (the
    copy an Instructor's save makes, slice 018b, still carries the English text and gets these
    fields)."""
    translate_copy(source, locale, **fields)


@transaction.atomic
def ensure_partner() -> PartnerInstitute:
    """The English partner record plus its translations (created once, never overwritten)."""
    english = Locale.objects.get(language_code=DEFAULT_LANGUAGE)
    shared = {key: PARTNER[key] for key in ("whatsapp", "phone", "opens_at", "closes_at")}
    record, _ = PartnerInstitute.objects.get_or_create(
        locale=english,
        defaults={**shared, "open_days": list(PARTNER["open_days"]), **PARTNER["en"]},
    )
    if not record.phone:  # records made before the owner gave a phone (017 FR-015a)
        record.phone = PARTNER["phone"]
        record.save(update_fields=["phone"])
    for locale in _other_locales():
        texts = PARTNER.get(locale.language_code)
        if texts:
            _translate(record, locale, texts)
    # the phone is synchronised: translations made before it was set get it too (never overwritten)
    PartnerInstitute.objects.filter(translation_key=record.translation_key, phone="").update(
        phone=record.phone
    )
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
    """The English `/institute` page, created as an empty draft when missing.

    `ensure_institute_pages()` fills and publishes it once (slice 017).
    """
    page = InstitutePage.objects.filter(locale__language_code=DEFAULT_LANGUAGE).first()
    if page is None:
        home = HomePage.objects.get(locale__language_code=DEFAULT_LANGUAGE)
        page = InstitutePage(title=PAGE_TITLE, slug=INSTITUTE_SLUG, live=False)
        home.add_child(instance=page)
        page.save_revision()
    return page


def _page_texts(page: Any, language: str, teachers: list[int]) -> None:
    texts = INSTITUTE_PAGE[language]
    page.title = texts["title"]
    page.seo_title = texts["seo_title"]
    page.search_description = texts["search_description"]
    page.body = institute_body(language, teachers)


@transaction.atomic
def ensure_institute_pages(teachers: list[int], *, reset: bool = False) -> InstitutePage:
    """`/institute` live with the default composition, once (017 research R8, FR-003).

    While the English page has never been published (`first_published_at` is Wagtail's record of
    that), it gets the default body and is published, with its translations. Once anyone has
    published it, it is left alone, even when unpublished again; `reset` (dev `seed_cms --force`)
    writes the default again. The gallery page is created as an empty draft.
    """
    page = ensure_institute_page()
    if reset or page.first_published_at is None:
        _page_texts(page, DEFAULT_LANGUAGE, teachers)
        page.save_revision().publish()
        for locale in _other_locales():
            if locale.language_code not in INSTITUTE_PAGE:
                continue
            translation = page.get_translation_or_none(locale)
            if translation is None:
                translation = page.copy_for_translation(locale, copy_parents=False)
            translation = translation.specific
            _page_texts(translation, locale.language_code, teachers)
            translation.save_revision().publish()
    ensure_gallery_page(page)
    return page


def ensure_gallery_page(institute: InstitutePage) -> InstituteGalleryPage:
    """`/institute/gallery` as an empty draft (plus translations): the Owner publishes it."""
    gallery = InstituteGalleryPage.objects.filter(locale=institute.locale).first()
    if gallery is None:
        institute.refresh_from_db()  # tree fields
        gallery = InstituteGalleryPage(
            title=INSTITUTE_PAGE[DEFAULT_LANGUAGE]["gallery_title"], slug=GALLERY_SLUG, live=False
        )
        institute.add_child(instance=gallery)
        gallery.save_revision()
    for locale in _other_locales():
        texts = INSTITUTE_PAGE.get(locale.language_code)
        parent = institute.get_translation_or_none(locale)
        if not texts or parent is None or gallery.get_translation_or_none(locale) is not None:
            continue
        translation = gallery.copy_for_translation(locale, copy_parents=False).specific
        translation.title = texts["gallery_title"]
        translation.save_revision()
    return gallery
