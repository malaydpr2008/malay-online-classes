"""Research R1: rows of an institute are reached only through `of(institute)` and named ways in."""

from __future__ import annotations

import re
from pathlib import Path

from django.apps import apps

from setu import models

APP = Path(models.__file__).parent.parent
TENANT = [
    *("Paper", "Person", "Invite", "Record"),
    *("Course", "Batch", "FormChoices", "Registration", "Student", "StudentAccess", "StudentLog"),
    *("Series", "JoinCode", "StudentPaper", "PublicPage", "PagePicture"),
    *("DocumentSettings", "IssuedDocument", "ClassDay", "Mark", "ClassDayLog"),
]
NAMED = [
    "of",
    "held_by",
    "headcount",
    "with_digest",
    "with_code",
    "expired",
    "waiting",
    "decided_before",
    "declined_before",
]
USE = re.compile(
    rf"\b({'|'.join(TENANT)})\.(?:_default_manager|_base_manager|objects)\b(.{{0,40}})", re.S
)
ALLOWED = re.compile(rf"\.(?:{'|'.join(NAMED)})\(|\.create\(\s*institute=")


def sources(root: Path) -> list[Path]:
    skip = {"tests", "migrations", ".venv"}
    return [path for path in root.rglob("*.py") if not skip & set(path.parts)]


def test_no_query_forgets_the_institute():
    found = 0
    for path in sources(APP):
        for use in USE.finditer(path.read_text(encoding="utf-8")):
            found += 1
            assert ALLOWED.match(use.group(2)), f"{path.name}: {use.group(0)}"
    assert found > 15


def test_every_tenant_model_is_watched():
    rows = {
        model.__name__
        for model in apps.get_app_config("setu").get_models()
        if any(field.name == "institute" for field in model._meta.get_fields())
    }
    assert rows == set(TENANT)


def test_other_apps_stay_out_of_the_models():
    # public functions, lazily; cms/models.py asks `setu.addresses.name_taken` for pages under
    # /institute (slice 026c US4)
    allowed = {"accounts/privacy.py", "accounts/serializers.py", "cms/models.py"}
    for path in sources(APP.parent):
        name = path.relative_to(APP.parent).as_posix()
        text = path.read_text(encoding="utf-8")
        if name.startswith("setu/") or not re.search(r"\bfrom setu\b|\bimport setu\b", text):
            continue
        assert name in allowed and "setu.models" not in text, name
