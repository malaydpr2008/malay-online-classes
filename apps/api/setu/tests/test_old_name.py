"""Slice 026c (owner, 2026-12-13; ADR-0020): people never read "Vidya Setu" again, in either
language.

Code comments may name the old name only as "formerly Vidya Setu". History (migrations, tests) is
left alone.
"""

from __future__ import annotations

import re
from pathlib import Path

from django.apps import apps

from setu import workspace_views
from setu.models import SetuSettings
from telegram import texts

API = Path(__file__).resolve().parents[2]
OLD = re.compile(r"vidya\s*setu|विद्या\s*सेतु", re.IGNORECASE)
HISTORY = "formerly Vidya Setu"


def _speaks(text: str) -> bool:
    return bool(OLD.search(text.replace(HISTORY, "")))


def test_no_bot_or_email_text_says_it() -> None:
    found = [key for key, pair in texts.TEXTS.items() for text in pair if _speaks(text)]
    assert not found


def test_no_staff_label_says_it() -> None:
    assert not _speaks(str(apps.get_app_config("setu").verbose_name))
    assert not _speaks(str(SetuSettings._meta.verbose_name))
    assert not _speaks(workspace_views.InstitutesPage.page_title)


def test_no_template_or_source_file_says_it() -> None:
    found = []
    for path in sorted(API.rglob("*")):
        relative = path.relative_to(API).as_posix()
        if path.suffix not in {".py", ".html", ".txt"} or relative.startswith(".venv/"):
            continue
        if "/migrations/" in relative or "/tests/" in relative:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if _speaks(line):
                found.append(f"{relative}:{number}: {line.strip()}")
    assert not found, "\n".join(found)


def test_words_that_only_look_alike_pass() -> None:
    assert not _speaks("विद्यार्थी और विद्यालय")
