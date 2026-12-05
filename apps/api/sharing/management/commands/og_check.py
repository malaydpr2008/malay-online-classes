"""Render sample preview cards to look at them (slice 008, `just og-check`).

Draws one card per kind of published content in English and Hindi, plus the site cards, into a
folder and prints each path and its render time. `--golden` rewrites the Hindi golden image used by
`sharing/tests/test_render.py` (only after a deliberate change to the drawing).
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from PIL import features

from blog import public as blog_public
from courses.models import Format
from courses.public import public_courses, public_lessons, public_paths, public_subjects
from qa.public import public_questions
from sharing import cards
from sharing.render import render

GOLDEN = Path(__file__).resolve().parents[2] / "tests" / "golden" / "hi-title.png"


class Command(BaseCommand):
    help = "Render sample preview cards (en + hi) and print their paths and timings."

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument("--out", default="og-check", help="Folder for the JPEGs")
        parser.add_argument("--golden", action="store_true", help="Rewrite the Hindi golden PNG")

    def handle(self, *args: Any, **options: Any) -> None:
        if not features.check("raqm"):
            raise CommandError("Pillow has no Raqm: install libraqm0 (Hindi would be wrong)")
        if options["golden"]:
            self.write_golden()
            return
        out = Path(options["out"])
        out.mkdir(parents=True, exist_ok=True)
        for card in self.samples():
            started = time.perf_counter()
            data = render(card)
            elapsed = (time.perf_counter() - started) * 1000
            target = out / f"{card.kind}-{card.locale}.jpg"
            target.write_bytes(data)
            self.stdout.write(f"{target}  {elapsed:5.0f} ms  {len(data) // 1024} KB  {card.title}")

    def samples(self) -> list[cards.Card]:
        found: list[cards.Card] = []
        courses = list(public_courses().select_related("subject", "cover"))
        series = next((c for c in courses if c.format != Format.MASTERCLASS), None)
        master = next((c for c in courses if c.format == Format.MASTERCLASS), None)
        for locale in cards.LANGUAGES:
            if series:
                found.append(cards.course_card(series, locale))
                lessons = public_lessons(series)
                if lessons:
                    found.append(cards.lesson_card(lessons[0], locale, series))
            if master:
                found.append(cards.course_card(master, locale))
            if path := public_paths().first():
                found.append(cards.path_card(path, locale))
            if subject := public_subjects().first():
                found.append(cards.subject_card(subject, locale))
            if question := public_questions().first():
                found.append(cards.question_card(question, locale))
            if article := blog_public.public_articles().order_by("pk").first():
                found.append(cards.article_card(article, locale))
            if card := cards.blog_card("home", locale):
                found.append(card)
            found.append(cards.site_card("home", locale))
        return found

    def write_golden(self) -> None:
        from sharing.tests.test_render import HINDI, card

        image = render(card(title=HINDI, locale="hi", badge="कोर्स"))
        from io import BytesIO

        from PIL import Image

        GOLDEN.parent.mkdir(parents=True, exist_ok=True)
        Image.open(BytesIO(image)).convert("L").save(GOLDEN, "PNG", optimize=True)
        self.stdout.write(f"wrote {GOLDEN}")
