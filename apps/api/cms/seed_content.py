"""Default CMS content (FR-026): the home composition, legal pages, navigation and footer, en + hi.

Honest placeholders only: no fabricated testimonials or numeric claims (spec Assumptions).
Raw StreamField data; every struct lists all of its fields.
"""

from __future__ import annotations

from typing import Any

from cms.blocks.common import OUTLINE, SOLID
from institute.content import BAND

Raw = dict[str, Any]


def options(**overrides: str) -> Raw:
    return {
        "theme": "default",
        "spacing": "md",
        "width": "default",
        "anchor_id": "",
        "visible_on": "all",
        **overrides,
    }


def link(label: str = "", url: str = "") -> Raw:
    return {"label": label, "page": None, "url": url, "whatsapp": False, "call": False}


def cta(label: str = "", url: str = "", style: str = "solid") -> Raw:
    return {"link": link(label, url), **(SOLID if style == "solid" else OUTLINE)}


NO_IMAGE: Raw = {"image": None, "alt": "", "decorative": False}


def page_link(label: str, page: int | None) -> Raw:
    """A link to a CMS page; hidden by the API while that page is a draft (016 research R1)."""
    return {"label": label, "page": page, "url": "", "whatsapp": False, "call": False}


def whatsapp_link(label: str) -> Raw:
    """A link that opens WhatsApp with the partner institute (016 research R3)."""
    return {"label": label, "page": None, "url": "", "whatsapp": True, "call": False}


def call_link(label: str) -> Raw:
    """A link that calls the partner institute (017 research R2)."""
    return {"label": label, "page": None, "url": "", "whatsapp": False, "call": True}


def band(t: dict[str, Any], institute_page: int | None, teachers: list[int]) -> list[Raw]:
    """The Shreeji Tutorials band: four accent sections that read as one (016 research R4)."""
    b = t["band"]
    return [
        {
            "type": "heading",
            "value": {
                "eyebrow": b["eyebrow"],
                "title": b["title"],
                "subtitle": b["subtitle"],
                "align": "start",
                "level": "h2",
                "options": options(theme="accent", spacing="sm"),
            },
        },
        {
            "type": "stats",
            "value": {
                "heading": "",
                "items": [
                    {"value": value, "prefix": "", "suffix": suffix, "label": label}
                    for value, suffix, label in b["stats"]
                ],
                "options": options(theme="accent", spacing="none"),
            },
        },
        {
            "type": "instructor_spotlight",
            "value": {
                "variant": "grid",
                "heading": "",
                "source": "chosen",
                "instructors": teachers,
                "options": options(theme="accent", spacing="none"),
            },
        },
        {
            "type": "cta_banner",
            "value": {
                "variant": "simple",
                "title": b["batches"],
                "body": "",
                "buttons": [
                    {"link": page_link(b["see"], institute_page), **SOLID},
                    {"link": whatsapp_link(b["whatsapp"]), **OUTLINE},
                ],
                "image": NO_IMAGE,
                "options": options(theme="accent", spacing="sm"),
            },
        },
    ]


def home_body(
    t: dict[str, Any], institute_page: int | None = None, teachers: list[int] | None = None
) -> list[Raw]:
    """The default home (docs/05 § Home page, 016 contracts/home-composition.md).

    `institute_page` is the English InstitutePage's id; `teachers` are the English Instructor ids.
    """
    return [
        {
            "type": "hero",
            "value": {
                "variant": "gradient-mesh",
                "eyebrow": t["eyebrow"],
                "title": t["hero_title"],
                "subtitle": t["hero_subtitle"],
                "primary_cta": cta(t["cta_browse"], "/courses"),
                "secondary_cta": {
                    "link": page_link(t["cta_institute"], institute_page),
                    **OUTLINE,
                },
                "image": NO_IMAGE,
                "options": options(spacing="lg"),
            },
        },
        {
            "type": "stats",
            "value": {
                "heading": "",
                "items": [
                    {"value": stat[0], "prefix": "", "suffix": stat[1], "label": stat[2]}
                    for stat in t["stats"]
                ],
                "options": options(theme="muted", spacing="md"),
            },
        },
        # renders nothing until a signed-in Learner has a course in progress
        {"type": "continue_learning", "value": {"heading": "", "options": options(spacing="md")}},
        # renders nothing until courses are featured
        {
            "type": "course_carousel",
            "value": {
                "heading": t["featured_heading"],
                "source": "featured",
                "subject": None,
                "tag": None,
                "courses": [],
                "limit": 8,
                "card_size": "m",
                "see_all": True,
                "options": options(spacing="md"),
            },
        },
        # renders nothing while the blog is a draft (slice 018)
        {
            "type": "article_list",
            "value": {
                "heading": t["blog_heading"],
                "source": "latest",
                "category": None,
                "tag": None,
                "articles": [],
                "count": 3,
                "layout": "grid",
                "more_link": True,
                "options": options(spacing="md"),
            },
        },
        *band(t, institute_page, teachers or []),
        # renders nothing until an Editor chooses public paths
        {
            "type": "path_showcase",
            "value": {
                "heading": t["paths_heading"],
                "variant": "cards",
                "paths": [],
                "options": options(spacing="md"),
            },
        },
        # renders nothing until Questions are published (slice 007)
        {
            "type": "qa_highlights",
            "value": {
                "heading": t["answers_heading"],
                "source": "latest",
                "questions": [],
                "limit": 4,
                "see_all": True,
                "options": options(spacing="md"),
            },
        },
        # renders nothing until testimonials are approved (never invented)
        {
            "type": "testimonials",
            "value": {
                "variant": "carousel",
                "heading": t["testimonials_heading"],
                "source": "latest",
                "count": 6,
                "items": [],
                "options": options(spacing="md"),
            },
        },
        # compact donation strip (no QR, no script; slice 009)
        upi_card(t, "compact", spacing="sm"),
        {
            "type": "faq",
            "value": {
                "heading": t["faq_heading"],
                "items": [{"question": q, "answer": f"<p>{a}</p>"} for q, a in t["faq"]],
                "faq_schema": True,
                "options": options(width="narrow", spacing="lg"),
            },
        },
    ]


HOME: dict[str, dict[str, Any]] = {
    "en": {
        "title": "Home",
        "seo_title": "Free video and text courses · Malay Online Classes",
        "search_description": (
            "Learn for free with well-structured video and text courses in English and Hindi "
            "from Malay Online Classes."
        ),
        "eyebrow": "Learning that is free for everyone",
        "hero_title": "Learn anything, in your language — free.",
        "hero_subtitle": (
            "Clear, well-structured video and text courses in English and Hindi. "
            "No fees, no sign-up needed to start."
        ),
        "cta_browse": "Browse free courses",
        "cta_institute": "Visit Shreeji Tutorials",
        "featured_heading": "Featured courses",
        "paths_heading": "Learning paths",
        "testimonials_heading": "What learners say",
        "band": BAND["en"],
        "stats": [
            (100, "%", "free, every course"),
            (2, "", "languages: English and Hindi"),
            (0, "", "ads or paywalls"),
            (24, "/7", "learn at any time"),
        ],
        "upi_heading": "Support free learning",
        "upi_appeal": "Every course here is free. A small UPI donation keeps it that way.",
        "answers_heading": "Latest video answers",
        "blog_heading": "From the blog",
        "faq_heading": "Frequently asked questions",
        "faq": [
            ("Are the courses really free?",
             "Yes. Every online course is free to watch and read. Donations help keep it that way."),
            ("Do I need an account to start?",
             "No. You can watch and read without signing up. An account saves your progress "
             "and lets you join discussions."),
            ("Which languages are the courses in?",
             "English and Hindi. You can switch the whole site between them at any time."),
        ],
    },
    "hi": {
        "title": "होम",
        "seo_title": "मुफ़्त वीडियो और टेक्स्ट कोर्स · मलय ऑनलाइन क्लासेस",
        "search_description": (
            "मलय ऑनलाइन क्लासेस के साथ हिन्दी और अंग्रेज़ी में सुव्यवस्थित वीडियो और टेक्स्ट कोर्स "
            "से मुफ़्त में सीखें।"
        ),
        "eyebrow": "सबके लिए मुफ़्त पढ़ाई",
        "hero_title": "अपनी भाषा में कुछ भी सीखिए — बिल्कुल मुफ़्त।",
        "hero_subtitle": (
            "हिन्दी और अंग्रेज़ी में साफ़-सुथरे, सुव्यवस्थित वीडियो और टेक्स्ट कोर्स। "
            "कोई फ़ीस नहीं, शुरू करने के लिए साइन-अप भी ज़रूरी नहीं।"
        ),
        "cta_browse": "मुफ़्त कोर्स देखें",
        "cta_institute": "श्रीजी ट्यूटोरियल्स में आइए",
        "featured_heading": "चुने हुए कोर्स",
        "paths_heading": "सीखने के रास्ते",
        "testimonials_heading": "सीखने वाले क्या कहते हैं",
        "band": BAND["hi"],
        "stats": [
            (100, "%", "मुफ़्त, हर कोर्स"),
            (2, "", "भाषाएँ: हिन्दी और अंग्रेज़ी"),
            (0, "", "विज्ञापन या पेवॉल"),
            (24, "/7", "जब चाहें तब पढ़ें"),
        ],
        "upi_heading": "मुफ़्त पढ़ाई में सहयोग करें",
        "upi_appeal": "यहाँ हर कोर्स मुफ़्त है। UPI से छोटा-सा दान इसे मुफ़्त बनाए रखता है।",
        "answers_heading": "नए वीडियो उत्तर",
        "blog_heading": "ब्लॉग से",
        "faq_heading": "अक्सर पूछे जाने वाले सवाल",
        "faq": [
            ("क्या कोर्स सच में मुफ़्त हैं?",
             "हाँ। हर ऑनलाइन कोर्स देखने और पढ़ने के लिए मुफ़्त है। आपका सहयोग इसे ऐसा ही बनाए रखता है।"),
            ("क्या शुरू करने के लिए खाता ज़रूरी है?",
             "नहीं। आप बिना साइन-अप किए देख और पढ़ सकते हैं। खाता बनाने से आपकी प्रगति सहेजी जाती है "
             "और आप चर्चाओं में शामिल हो सकते हैं।"),
            ("कोर्स किन भाषाओं में हैं?",
             "हिन्दी और अंग्रेज़ी में। आप कभी भी पूरी साइट की भाषा बदल सकते हैं।"),
        ],
    },
}  # fmt: skip

LEGAL_VERSION = "0.1"

LEGAL: dict[str, dict[str, Any]] = {
    "en": {
        "container": "Legal",
        "draft": "Draft — this text will be replaced by the final legal version before launch.",
        "terms": ("Terms of use", [
            "Malay Online Classes provides free courses for learning. You may watch and read them "
            "for personal, non-commercial study.",
            "When you create an account, keep your password safe and don't share your account.",
            "Be respectful in comments. We may remove content or accounts that break these rules "
            "or the law.",
            "Course content belongs to Malay Online Classes and its teachers. Don't republish it "
            "without permission.",
        ]),
        "privacy": ("Privacy notice", [
            "We collect only what we need to run your account: your name, email, optional phone "
            "number, language and learning activity.",
            "We use it to sign you in, save your progress and contact you about your account. "
            "We don't sell your data.",
            "If you learn without signing in, your progress stays in your browser and is not sent "
            "to us. When you sign in, it moves to your account so you can continue on any device.",
            "You can download your data or delete your account at any time from My account → "
            "Privacy.",
            "For privacy questions, contact us using the details on our contact page.",
        ]),
    },
    "hi": {
        "container": "कानूनी",
        "draft": "मसौदा — लॉन्च से पहले इस पाठ की जगह अंतिम कानूनी संस्करण आएगा।",
        "terms": ("उपयोग के नियम", [
            "मलय ऑनलाइन क्लासेस पढ़ाई के लिए मुफ़्त कोर्स देता है। आप इन्हें निजी, गैर-व्यावसायिक "
            "पढ़ाई के लिए देख और पढ़ सकते हैं।",
            "खाता बनाने पर अपना पासवर्ड सुरक्षित रखें और अपना खाता किसी के साथ साझा न करें।",
            "टिप्पणियों में सम्मान बनाए रखें। नियम या कानून तोड़ने वाली सामग्री या खाते हम हटा सकते हैं।",
            "कोर्स की सामग्री मलय ऑनलाइन क्लासेस और उसके शिक्षकों की है। बिना अनुमति इसे दोबारा "
            "प्रकाशित न करें।",
        ]),
        "privacy": ("गोपनीयता सूचना", [
            "हम आपका खाता चलाने के लिए सिर्फ़ ज़रूरी जानकारी लेते हैं: आपका नाम, ईमेल, वैकल्पिक फ़ोन "
            "नंबर, भाषा और पढ़ाई की गतिविधि।",
            "इसका इस्तेमाल साइन इन करने, आपकी प्रगति सहेजने और आपके खाते के बारे में संपर्क के लिए "
            "होता है। हम आपका डेटा बेचते नहीं हैं।",
            "अगर आप बिना साइन इन किए पढ़ते हैं, तो आपकी प्रगति आपके ब्राउज़र में ही रहती है और हमें "
            "नहीं भेजी जाती। साइन इन करने पर वह आपके खाते में आ जाती है, ताकि आप किसी भी डिवाइस पर जारी रख सकें।",
            "आप कभी भी मेरा खाता → गोपनीयता से अपना डेटा डाउनलोड कर सकते हैं या खाता हटा सकते हैं।",
            "गोपनीयता से जुड़े सवालों के लिए हमारे संपर्क पेज पर दी गई जानकारी से हमसे संपर्क करें।",
        ]),
    },
}  # fmt: skip


def legal_body(draft: str, paragraphs: list[str]) -> list[Raw]:
    html = f"<p><em>{draft}</em></p>" + "".join(f"<p>{p}</p>" for p in paragraphs)
    return [
        {
            "type": "rich_text",
            "value": {"body": html, "options": options(width="narrow", spacing="sm")},
        }
    ]


# The Shreeji Tutorials entry links to the InstitutePage with the page chooser, so it hides itself while that page
# is a draft (016 research R1). `INSTITUTE` marks it; `entry()` turns it into a page link (or drops it).
INSTITUTE = "/institute"
# The Blog entry is a page link to the BlogIndexPage too, hidden until the Owner publishes it (018 R13).
BLOG = "/blog"
PAGE_ENTRIES = (INSTITUTE, BLOG)

NAVIGATION: dict[str, list[tuple[str, str]]] = {
    "en": [("Courses", "/courses"), ("Answers", "/answers"), ("Blog", BLOG), ("Shreeji Tutorials", INSTITUTE), ("Donate", "/donate")],
    "hi": [("कोर्स", "/courses"), ("जवाब", "/answers"), ("ब्लॉग", BLOG), ("श्रीजी ट्यूटोरियल्स", INSTITUTE), ("सहयोग करें", "/donate")],
}  # fmt: skip

FOOTER: dict[str, dict[str, Any]] = {
    "en": {
        "about": "Free, well-structured courses in English and Hindi — plus offline classes at our institute.",
        "copyright": "© {year} Malay Online Classes. All rights reserved.",
        "columns": [("Explore", [*NAVIGATION["en"], ("About us", "/about")]), ("Legal", [("Terms", "/legal/terms"), ("Privacy", "/legal/privacy")])],
    },
    "hi": {
        "about": "हिन्दी और अंग्रेज़ी में मुफ़्त, सुव्यवस्थित कोर्स — और हमारे संस्थान में ऑफ़लाइन कक्षाएँ भी।",
        "copyright": "© {year} मलय ऑनलाइन क्लासेस। सर्वाधिकार सुरक्षित।",
        "columns": [("देखें", [*NAVIGATION["hi"], ("हमारे बारे में", "/about")]), ("कानूनी", [("नियम", "/legal/terms"), ("गोपनीयता", "/legal/privacy")])],
    },
}  # fmt: skip


def entry(
    label: str, url: str, institute_page: int | None, blog_page: int | None = None
) -> Raw | None:
    """A menu or footer link; the institute and blog entries are page links, or nothing without
    their page."""
    if url in PAGE_ENTRIES:
        page = institute_page if url == INSTITUTE else blog_page
        return page_link(label, page) if page else None
    return link(label, url)


def nav_items(
    language: str, institute_page: int | None = None, blog_page: int | None = None
) -> list[Raw]:
    links = (entry(label, url, institute_page, blog_page) for label, url in NAVIGATION[language])
    return [{"type": "link", "value": value} for value in links if value]


def footer_columns(
    language: str, institute_page: int | None = None, blog_page: int | None = None
) -> list[Raw]:
    return [
        {
            "type": "column",
            "value": {
                "title": title,
                "links": [
                    value
                    for label, url in links
                    if (value := entry(label, url, institute_page, blog_page)) is not None
                ],
            },
        }
        for title, links in FOOTER[language]["columns"]
    ]


# ── Our goals & donate (slice 009, research R1) ──────────────────────────────────────────────


def upi_card(t: dict[str, Any], variant: str = "full", spacing: str = "md") -> Raw:
    return {
        "type": "upi_donation",
        "value": {
            "variant": variant,
            "heading": t["upi_heading"],
            "appeal": t["upi_appeal"],
            "amounts": [100, 500, 1000] if variant == "full" else [],
            "options": options(spacing=spacing),
        },
    }


def donate_body(t: dict[str, Any]) -> list[Raw]:
    return [
        {
            "type": "rich_text",
            "value": {
                "body": f"<p>{t['intro']}</p>",
                "options": options(width="narrow", spacing="sm"),
            },
        },
        {
            "type": "goal_progress",
            "value": {
                "heading": t["goals_heading"],
                "goals": [
                    {"title": title, "description": body, "target": target, "current": 0}
                    for title, body, target in t["goals"]
                ],
                "options": options(spacing="md"),
            },
        },
        upi_card(t),
        {
            "type": "timeline",
            "value": {
                "variant": "vertical",
                "heading": t["timeline_heading"],
                "items": [
                    {"title": title, "date_label": "", "body": body, "status": status}
                    for title, body, status in t["timeline"]
                ],
                "options": options(width="narrow", spacing="lg"),
            },
        },
        # renders nothing until an Admin approves a donor for the wall
        {
            "type": "supporters_wall",
            "value": {"heading": t["wall_heading"], "limit": 24, "options": options(spacing="md")},
        },
        {
            "type": "faq",
            "value": {
                "heading": t["faq_heading"],
                "items": [{"question": q, "answer": f"<p>{a}</p>"} for q, a in t["faq"]],
                "faq_schema": True,
                "options": options(width="narrow", spacing="lg"),
            },
        },
    ]


DONATE: dict[str, dict[str, Any]] = {
    "en": {
        "intro": (
            "Every course on this site is free, and it will stay free. Teaching, recording and "
            "running the site still cost money. If the lessons help you, a small UPI donation "
            "helps us make the next ones."
        ),
        "upi_heading": "Donate by UPI",
        "upi_appeal": "Any amount helps. Pay from any UPI app: no account, no card, no fees.",
        # honest placeholders: the Editor sets real targets; nothing is claimed as raised
        "goals_heading": "What your support pays for",
        "goals": [
            (
                "Keep every course free this year",
                "Hosting, video storage and the tools we teach with.",
                50000,
            ),
        ],
        "timeline_heading": "Where we are",
        "timeline": [
            ("Free online courses", "Video and text courses in English and Hindi.", "done"),
            ("Video answers", "Short videos that answer learners' questions.", "done"),
            ("Donations by UPI", "A simple way to support free learning.", "in_progress"),
            ("Mobile app", "The same courses in an app for Android and iPhone.", "planned"),
        ],
        "wall_heading": "Thank you, supporters",
        "faq_heading": "Questions about donating",
        "faq": [
            (
                "Is my donation tax-deductible?",
                "No. We don't issue tax (80G) receipts at the moment.",
            ),
            (
                "Do I have to tell you that I donated?",
                "No. Telling us is optional; it only helps us say thank you.",
            ),
            (
                "Do I need an account?",
                "No. Donating and learning both work without an account.",
            ),
        ],
    },
    "hi": {
        "intro": (
            "इस साइट का हर कोर्स मुफ़्त है और मुफ़्त ही रहेगा। फिर भी पढ़ाने, रिकॉर्ड करने और साइट "
            "चलाने में ख़र्च होता है। अगर पाठ आपके काम आते हैं, तो UPI से छोटा-सा दान अगले पाठ "
            "बनाने में हमारी मदद करता है।"
        ),
        "upi_heading": "UPI से दान करें",
        "upi_appeal": "कोई भी राशि मदद करती है। किसी भी UPI ऐप से भुगतान करें: न खाता, न कार्ड, न शुल्क।",
        "goals_heading": "आपका सहयोग किस काम आता है",
        "goals": [
            (
                "इस साल भी हर कोर्स मुफ़्त रखना",
                "होस्टिंग, वीडियो स्टोरेज और पढ़ाने के उपकरण।",
                50000,
            ),
        ],
        "timeline_heading": "हम कहाँ तक पहुँचे",
        "timeline": [
            ("मुफ़्त ऑनलाइन कोर्स", "हिंदी और अंग्रेज़ी में वीडियो और टेक्स्ट कोर्स।", "done"),
            ("वीडियो जवाब", "विद्यार्थियों के सवालों के छोटे वीडियो जवाब।", "done"),
            ("UPI से दान", "मुफ़्त पढ़ाई में सहयोग का आसान तरीका।", "in_progress"),
            ("मोबाइल ऐप", "Android और iPhone के लिए ऐप में वही कोर्स।", "planned"),
        ],
        "wall_heading": "धन्यवाद, सहयोगियों",
        "faq_heading": "दान से जुड़े सवाल",
        "faq": [
            (
                "क्या मेरे दान पर टैक्स छूट मिलेगी?",
                "नहीं। अभी हम टैक्स (80G) रसीद नहीं देते।",
            ),
            (
                "क्या मुझे दान के बारे में बताना ज़रूरी है?",
                "नहीं। बताना वैकल्पिक है; इससे हमें बस धन्यवाद कहने में मदद मिलती है।",
            ),
            (
                "क्या खाता ज़रूरी है?",
                "नहीं। दान और पढ़ाई, दोनों बिना खाते के होते हैं।",
            ),
        ],
    },
}


# ── About (slice 009) ───────────────────────────────────────────────────────────────────────


def about_body(t: dict[str, Any]) -> list[Raw]:
    """Intro, the teachers (all instructors), a call to action. The logo strip (#30) is left for
    Editors to add with real partners: the seed never invents organisations."""
    return [
        {
            "type": "rich_text",
            "value": {
                "body": "".join(f"<p>{paragraph}</p>" for paragraph in t["intro"]),
                "options": options(width="narrow", spacing="sm"),
            },
        },
        {
            "type": "instructor_spotlight",
            "value": {
                "variant": "grid",
                "heading": t["teachers_heading"],
                "source": "all",
                "instructors": [],
                "options": options(spacing="lg"),
            },
        },
        {
            "type": "cta_banner",
            "value": {
                "variant": "simple",
                "title": t["cta_title"],
                "body": t["cta_body"],
                "buttons": [
                    cta(t["cta_courses"], "/courses"),
                    cta(t["cta_donate"], "/donate", "outline"),
                ],
                "image": NO_IMAGE,
                "options": options(spacing="md"),
            },
        },
    ]


ABOUT: dict[str, dict[str, Any]] = {
    "en": {
        "title": "About us",
        "intro": [
            "Malay Online Classes makes clear, well-structured courses that anyone can use for free, "
            "in English and Hindi.",
            "We also teach in person at our institute. What we learn in the classroom shapes the "
            "courses you see here.",
        ],
        "teachers_heading": "Our teachers",
        "cta_title": "Start learning today",
        "cta_body": "Every course is free. No sign-up needed to start.",
        "cta_courses": "Browse free courses",
        "cta_donate": "Support us",
    },
    "hi": {
        "title": "हमारे बारे में",
        "intro": [
            "मलय ऑनलाइन क्लासेस साफ़ और सुव्यवस्थित कोर्स बनाता है, जिन्हें कोई भी हिंदी और "
            "अंग्रेज़ी में मुफ़्त पढ़ सकता है।",
            "हम अपने संस्थान में आमने-सामने भी पढ़ाते हैं। कक्षा में जो सीखते हैं, वही यहाँ के कोर्स को बेहतर बनाता है।",
        ],
        "teachers_heading": "हमारे शिक्षक",
        "cta_title": "आज ही पढ़ना शुरू करें",
        "cta_body": "हर कोर्स मुफ़्त है। शुरू करने के लिए खाता ज़रूरी नहीं।",
        "cta_courses": "मुफ़्त कोर्स देखें",
        "cta_donate": "हमें सहयोग दें",
    },
}
