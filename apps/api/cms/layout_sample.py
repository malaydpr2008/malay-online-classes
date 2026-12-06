"""Dev/CI sample landing page from library blocks only (`seed_cms --layout-sample`, 018a T038).

`/landing-sample` (en + hi) uses every layout tool: Sections in all six layouts across the shared
themes, a background photo, button rows in every style and size, the three card styles and the
saved block "Sample promo"; `/landing-sample/more` places that saved block inside a Section column.
It never touches other pages (SC-002). Honest placeholders only: no invented testimonials or
numbers (the testimonials block shows approved ones, so it is empty until there are some).
Never runs in production (the command refuses). Idempotent: the sample is rewritten each run.
"""

from __future__ import annotations

import io
from typing import Any

from django.core.files.images import ImageFile
from PIL import Image as PILImage
from wagtail.images.models import Image
from wagtail.models import Locale

from .models import SavedBlock, StandardPage
from .paths import site_root
from .seed_content import NO_IMAGE, link, options

Raw = dict[str, Any]
SLUG, CHILD_SLUG, PROMO = "landing-sample", "more", "Sample promo"
PHOTO_TITLE = "Layout sample: band background"

TEXT: dict[str, dict[str, Any]] = {
    "en": {
        "title": "Landing page sample",
        "more_title": "More from the sample",
        "eyebrow": "Layout tools",
        "hero": "One page, built from blocks",
        "hero_sub": "Sections, button rows, card styles and a saved block, without code.",
        "browse": "Browse courses",
        "about": "About us",
        "column": "A column of text in a {layout} section on the {theme} theme.",
        "section": "Sections hold blocks side by side",
        "section_sub": "Six layouts that stack on phones.",
        "photo": "A band with a background photo",
        "photo_body": "The overlay keeps the text readable in light and dark.",
        "buttons": "Every button style and size",
        "features": "Card styles",
        "feature_items": [
            ("Free lessons", "Every course is free to watch.", "book-open"),
            ("English and Hindi", "Read and watch in your language.", "languages"),
            ("Learn at your pace", "Pick up where you left off.", "clock"),
        ],
        "people": "Our teachers",
        "voices": "What learners say",
        "promo_title": "Start learning today",
        "promo_body": "Free courses in English and Hindi.",
        "promo_button": "Browse courses",
        "closing": "Ready when you are",
        "closing_button": "See all courses",
    },
    "hi": {
        "title": "लैंडिंग पेज का नमूना",
        "more_title": "नमूने से और",
        "eyebrow": "लेआउट टूल",
        "hero": "ब्लॉकों से बना एक पेज",
        "hero_sub": "सेक्शन, बटन की पंक्तियाँ, कार्ड की शैलियाँ और एक सहेजा गया ब्लॉक, बिना कोड के।",
        "browse": "कोर्स देखें",
        "about": "हमारे बारे में",
        "column": "{theme} थीम पर {layout} सेक्शन में लिखा एक कॉलम।",
        "section": "सेक्शन ब्लॉकों को अगल-बगल रखते हैं",
        "section_sub": "छह लेआउट, जो फ़ोन पर एक के नीचे एक आ जाते हैं।",
        "photo": "पृष्ठभूमि फ़ोटो वाली पट्टी",
        "photo_body": "ओवरले से लिखावट लाइट और डार्क दोनों में पढ़ने लायक रहती है।",
        "buttons": "बटन की हर शैली और आकार",
        "features": "कार्ड की शैलियाँ",
        "feature_items": [
            ("मुफ़्त पाठ", "हर कोर्स देखने के लिए मुफ़्त है।", "book-open"),
            ("अंग्रेज़ी और हिंदी", "अपनी भाषा में पढ़ें और देखें।", "languages"),
            ("अपनी रफ़्तार से सीखें", "जहाँ छोड़ा था, वहीं से शुरू करें।", "clock"),
        ],
        "people": "हमारे शिक्षक",
        "voices": "सीखने वाले क्या कहते हैं",
        "promo_title": "आज ही सीखना शुरू करें",
        "promo_body": "अंग्रेज़ी और हिंदी में मुफ़्त कोर्स।",
        "promo_button": "कोर्स देखें",
        "closing": "जब आप तैयार हों",
        "closing_button": "सभी कोर्स देखें",
    },
}

# (layout, theme, column align) — every layout, every shared theme
SECTIONS = [
    ("1", "default", "start"),
    ("1-1", "muted", "start"),
    ("2-1", "brand", "center"),
    ("1-2", "accent", "end"),
    ("1-1-1", "dark", "start"),
    ("1-1-1-1", "gradient", "start"),
]
COLUMNS = {"1": 1, "1-1": 2, "2-1": 2, "1-2": 2, "1-1-1": 3, "1-1-1-1": 4}
STYLES, SIZES = ("solid", "outline", "ghost", "link"), ("sm", "md", "lg")
ICONS = {"solid": "arrow-right", "outline": "download", "ghost": "play", "link": "external-link"}


def button(label: str, url: str, style: str = "solid", size: str = "lg", icon: str = "") -> Raw:
    return {"link": link(label, url), "style": style, "size": size, "icon": icon}


def heading(title: str, subtitle: str = "", eyebrow: str = "") -> Raw:
    return {"eyebrow": eyebrow, "title": title, "subtitle": subtitle, "align": "start"}


def text(html: str) -> Raw:
    return {"type": "rich_text", "value": {"body": html, "options": options(spacing="none")}}


def section(
    columns: list[list[Raw]],
    *,
    layout: str,
    theme: str,
    align: str = "start",
    title: str = "",
    subtitle: str = "",
    background: Raw | None = None,
) -> Raw:
    return {
        "type": "section",
        "value": {
            "heading": heading(title, subtitle),
            "layout": layout,
            "align": align,
            "background": background or NO_IMAGE,
            "columns": [{"blocks": blocks} for blocks in columns],
            "options": options(theme=theme, spacing="lg"),
        },
    }


def button_row(buttons: list[Raw], align: str = "start") -> Raw:
    return {
        "type": "button_row",
        "value": {"buttons": buttons, "align": align, "options": options(spacing="none")},
    }


def promo_content(t: dict[str, Any]) -> list[Raw]:
    return [
        {
            "type": "cta_banner",
            "value": {
                "variant": "gradient",
                "title": t["promo_title"],
                "body": t["promo_body"],
                "buttons": [button(t["promo_button"], "/courses", icon="arrow-right")],
                "image": NO_IMAGE,
                "options": options(),
            },
        }
    ]


def _photo() -> Image:
    existing = Image.objects.filter(title=PHOTO_TITLE).first()
    if existing is not None:
        return existing
    buffer = io.BytesIO()
    canvas = PILImage.new("RGB", (2400, 1200), (24, 60, 110))
    for x in range(0, 2400, 120):  # soft diagonal stripes: a busy background for the overlay
        canvas.paste((60, 110, 170), (x, 0, x + 40, 1200))
    canvas.save(buffer, "PNG")
    return Image.objects.create(
        title=PHOTO_TITLE, file=ImageFile(buffer, name="layout-sample-band.png")
    )


def landing_body(t: dict[str, Any], promo: int, photo: int) -> list[Raw]:
    bands = [
        section(
            [
                [text(f"<p>{t['column'].format(layout=layout, theme=theme)}</p>")]
                for _ in range(COLUMNS[layout])
            ],
            layout=layout,
            theme=theme,
            align=align,
            title=t["section"] if index == 0 else "",
            subtitle=t["section_sub"] if index == 0 else "",
        )
        for index, (layout, theme, align) in enumerate(SECTIONS)
    ]
    rows = [
        button_row(
            [
                button(
                    f"{style} {size}", "/courses", style, size, ICONS[style] if size != "md" else ""
                )
                for size in SIZES
            ]
        )
        for style in STYLES
    ]
    return [
        {
            "type": "hero",
            "value": {
                "variant": "gradient-mesh",
                "eyebrow": t["eyebrow"],
                "title": t["hero"],
                "subtitle": t["hero_sub"],
                "primary_cta": button(t["browse"], "/courses", icon="arrow-right"),
                "secondary_cta": button(t["about"], "/about", "outline"),
                "image": NO_IMAGE,
                "options": options(spacing="lg"),
            },
        },
        *bands,
        section(
            [[text(f"<p>{t['photo_body']}</p>")], []],
            layout="2-1",
            theme="dark",
            title=t["photo"],
            background={"image": photo, "alt": "", "decorative": True},
        ),
        section(
            [[{"type": "heading", "value": _heading_block(t["buttons"])}, *rows]],
            layout="1",
            theme="default",
        ),
        {
            "type": "feature_grid",
            "value": {
                "heading": t["features"],
                "heading_level": "h2",
                "columns": "3",
                "style": "icon",
                "items": [
                    {"icon": icon, "image": NO_IMAGE, "title": title, "body": body, "link": link()}
                    for title, body, icon in t["feature_items"]
                ],
                "card_style": "outlined",
                "options": options(theme="muted"),
            },
        },
        {
            "type": "instructor_spotlight",
            "value": {
                "variant": "grid",
                "heading": t["people"],
                "source": "all",
                "instructors": [],
                "card_style": "elevated",
                "options": options(),
            },
        },
        {
            "type": "testimonials",
            "value": {
                "variant": "grid",
                "heading": t["voices"],
                "source": "latest",
                "count": 3,
                "items": [],
                "card_style": "plain",
                "options": options(),
            },
        },
        {"type": "saved_block", "value": promo},
        section(
            [
                [
                    {"type": "heading", "value": _heading_block(t["closing"])},
                    button_row(
                        [button(t["closing_button"], "/courses", size="lg", icon="arrow-right")],
                        "center",
                    ),
                ]
            ],
            layout="1",
            theme="brand",
        ),
    ]


def _heading_block(title: str) -> Raw:
    return {
        "eyebrow": "",
        "title": title,
        "subtitle": "",
        "level": "h2",
        "align": "center",
        "options": options(spacing="none"),
    }


def more_body(t: dict[str, Any], promo: int) -> list[Raw]:
    return [
        section(
            [[text(f"<p>{t['section_sub']}</p>")], [{"type": "saved_block", "value": promo}]],
            layout="1-1",
            theme="muted",
            align="center",
            title=t["more_title"],
        )
    ]


def _promo() -> SavedBlock:
    english = Locale.objects.get(language_code="en")
    promo = SavedBlock.objects.filter(name=PROMO, locale=english).first()
    if promo is None:
        promo = SavedBlock(name=PROMO, locale=english, live=False, content=[])
    promo.purpose = "Sample: the closing promo of /landing-sample"
    promo.content = promo_content(TEXT["en"])
    promo.save()
    promo.save_revision().publish()
    hindi = promo.get_translation_or_none(Locale.objects.get(language_code="hi"))
    if hindi is None:
        hindi = promo.copy_for_translation(Locale.objects.get(language_code="hi"))
    hindi.content = promo_content(TEXT["hi"])
    hindi.save()
    hindi.save_revision().publish()
    return promo


def _page(parent: Any, slug: str, title: str, body: list[Raw]) -> StandardPage:
    page = StandardPage.objects.child_of(parent).filter(slug=slug).first()
    if page is None:
        page = StandardPage(title=title, slug=slug, body=body)
        parent.add_child(instance=page)
    else:
        page = page.specific
        page.title, page.body = title, body
    page.save_revision().publish()
    return page


def _hindi(page: StandardPage, title: str, body: list[Raw]) -> None:
    locale = Locale.objects.get(language_code="hi")
    hindi = page.get_translation_or_none(locale)
    if hindi is None:
        hindi = page.copy_for_translation(locale, copy_parents=False)
    hindi = hindi.specific
    hindi.title, hindi.body = title, body
    hindi.save_revision().publish()


def publish_layout_sample() -> StandardPage:
    home = site_root()
    if home is None:
        raise RuntimeError("Run seed_cms first: the sample goes under the home page.")
    promo, photo = _promo().pk, _photo().pk
    en, hi = TEXT["en"], TEXT["hi"]
    landing = _page(home, SLUG, en["title"], landing_body(en, promo, photo))
    _hindi(landing, hi["title"], landing_body(hi, promo, photo))
    more = _page(landing, CHILD_SLUG, en["more_title"], more_body(en, promo))
    _hindi(more, hi["more_title"], more_body(hi, promo))
    return landing
