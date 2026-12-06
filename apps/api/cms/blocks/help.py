"""What each block is for, in the block picker (slice 018b US3, research R5).

One plain sentence per block type, shown by Wagtail on hover and focus in the picker, with a picture
of the block as the website draws it (`static/cms/block-previews/{type}.jpg`, retaken by `just
block-shots`). The Owner may reword any sentence here. A new block needs a sentence and a picture:
`cms/tests/test_picker_help.py` fails otherwise.
"""

from __future__ import annotations

from typing import Any

PREVIEW_TEMPLATE = "cms/block_preview.html"

BLOCK_HELP: dict[str, str] = {
    "hero": "The big opening of a page: title, short text, buttons and a picture or video.",
    "rich_text": "Ordinary text: paragraphs, headings, lists, links and inline maths.",
    "heading": "A heading with an optional small label above and a line of text below.",
    "feature_grid": "Two to four columns of short points with an icon, a picture or a number.",
    "stats": "Two to four big numbers with a label, such as learners or lessons.",
    "course_carousel": "Course cards in a row: featured, newest, by subject or tag, or by hand.",
    "path_showcase": "Learning paths shown as steps or cards.",
    "qa_highlights": "A few answered Questions: the latest ones or chosen by hand.",
    "instructor_spotlight": "One teacher in large, or several teachers in a grid.",
    "testimonials": "What learners say: a sliding row, a wall of quotes or one big quote.",
    "timeline": "Steps or goals in order, each marked done, in progress or planned.",
    "image_text": "A picture beside a block of text, with an optional button.",
    "figure": "One picture with an optional caption.",
    "gallery": "Several photos in a grid; each opens large on tap.",
    "video": "One video from the Videos library or YouTube, with an optional caption.",
    "quote": "A quotation set apart from the text, with who said it.",
    "callout": "A coloured box for a note, tip, warning, important point or exam tip.",
    "code": "Program code with its language, a file name and highlighted lines.",
    "math": "A maths formula on its own line, written in LaTeX.",
    "table": "A table of rows and columns that scrolls sideways on phones.",
    "faq": "Questions that open to show their answers; search engines read them as an FAQ.",
    "tabs": "Two to six tabs, each holding simple blocks: compare things side by side.",
    "downloads": "Files to download, each shown as a card with its type and size.",
    "cta_banner": "A wide band inviting readers to act, with up to two buttons.",
    "upi_donation": "Donate with UPI: pay buttons on phones and a QR code on computers.",
    "goal_progress": "A fundraising goal with a progress bar.",
    "contact_map": "The institute's address, hours, phone, WhatsApp and a directions link.",
    "announcement": "A short notice in a coloured bar: info, success or urgent.",
    "logo_strip": "A row of partner logos, grey until pointed at.",
    "divider": "A line, dots, a wave or empty space between parts of a page.",
    "columns": "Two or three columns side by side, each holding simple blocks.",
    "continue_learning": "Signed-in learners see the courses they started; others see nothing.",
    "supporters_wall": "Donors who asked to be shown, with their messages (never amounts).",
    "institute_gallery": "The institute's photos, student work and films, from the gallery page.",
    "article_list": "Blog article cards: the latest, by category or tag, or chosen by hand.",
    "section": "Lays out blocks in one to four columns, with an optional heading and background.",
    "button_row": "One to three buttons in a row, aligned left, centre or right.",
}

# children that are not a design to choose: the placement shows the saved block's own name
NO_HELP = frozenset({"saved_block"})


def apply_picker_help(stream: Any) -> None:
    """Give each child of a body stream its sentence and its picture (the picker reads both from
    `meta`; `meta` is not part of a block's migration state, so this changes no migration)."""
    for name, child in stream.child_blocks.items():
        if name in NO_HELP or name not in BLOCK_HELP:
            continue
        child.meta.description = BLOCK_HELP[name]
        child.meta.preview_template = PREVIEW_TEMPLATE
