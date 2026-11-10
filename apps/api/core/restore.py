"""Restore-drill check (slice 014, US5; contract specs/014-production-ops/contracts/).


`snapshot(alias)` reads one database: applied migrations, the row count of every table the project
owns (plus Wagtail pages, revisions, images and documents), and whether published content loads.
`compare(live, restored)` judges the restored copy. Only counts and table names are ever read out of
rows' tables, never field values, so the report holds no personal data.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.db import DatabaseError, connections, transaction

EXTRA_APPS = {"wagtailcore", "wagtailimages", "wagtaildocs"}


@dataclass
class Snapshot:
    migrations: dict[tuple[str, str], datetime]
    counts: dict[str, int | None]  # None: the table is missing
    content: dict[str, str]  # "ok", "none" (nothing published) or "failed: <error>"


@dataclass
class TableResult:
    table: str
    live: int | None
    restored: int | None
    result: str  # ok | missing | short | extra


@dataclass
class Report:
    tables: list[TableResult] = field(default_factory=list)
    migrations: str = "ok"
    content: dict[str, str] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.problems

    def as_dict(self) -> dict[str, object]:
        return {
            "result": "PASS" if self.passed else "FAIL",
            "problems": self.problems,
            "warnings": self.warnings,
            "migrations": self.migrations,
            "content": self.content,
            "tables": [asdict(t) for t in self.tables],
        }


def checked_tables() -> list[str]:
    """Every concrete table of the project's own apps, plus Wagtail's content tables."""
    base = Path(settings.BASE_DIR).resolve()
    tables: set[str] = set()
    for config in apps.get_app_configs():
        own = Path(config.path).resolve().is_relative_to(base) and ".venv" not in config.path
        if not (own or config.label in EXTRA_APPS):
            continue
        for model in config.get_models(include_auto_created=True):
            meta = model._meta
            if meta.managed and not meta.proxy:
                tables.add(meta.db_table)
    return sorted(tables)


def _count(alias: str, table: str) -> int | None:
    connection = connections[alias]
    try:
        with transaction.atomic(using=alias), connection.cursor() as cursor:
            cursor.execute(f"SELECT count(*) FROM {connection.ops.quote_name(table)}")  # noqa: S608
            row = cursor.fetchone()
            return int(row[0]) if row else 0
    except DatabaseError:
        return None


def _migrations(alias: str) -> dict[tuple[str, str], datetime]:
    with transaction.atomic(using=alias), connections[alias].cursor() as cursor:
        cursor.execute("SELECT app, name, applied FROM django_migrations")
        return {(app, name): applied for app, name, applied in cursor.fetchall()}


def _content(alias: str) -> dict[str, str]:
    """Published content and site settings load from this database (no values are kept)."""
    from wagtail.models import Revision

    from cms.models import SiteSettings
    from courses.models import CoursePage, LessonPage
    from qa.models import QuestionPage

    results: dict[str, str] = {}
    for name, model in (("course", CoursePage), ("lesson", LessonPage), ("question", QuestionPage)):
        try:
            with transaction.atomic(using=alias):
                page = model.objects.using(alias).live().order_by("pk").first()
                if page is None:
                    results[name] = "none"
                    continue
                if page.latest_revision_id is not None:
                    revision = Revision.objects.using(alias).get(pk=page.latest_revision_id)
                    if not isinstance(revision.content, dict):
                        raise ValueError("revision content is not an object")
                results[name] = "ok"
        except Exception as exc:
            results[name] = f"failed: {type(exc).__name__}"
    try:
        with transaction.atomic(using=alias):
            SiteSettings.objects.using(alias).first()
        results["site_settings"] = "ok"
    except Exception as exc:
        results["site_settings"] = f"failed: {type(exc).__name__}"
    return results


def snapshot(alias: str) -> Snapshot:
    return Snapshot(
        migrations=_migrations(alias),
        counts={table: _count(alias, table) for table in checked_tables()},
        content=_content(alias),
    )


def compare(
    live: Snapshot,
    restored: Snapshot,
    *,
    tolerance: float = 0.02,
    min_diff: int = 5,
    backup_time: datetime | None = None,
) -> Report:
    report = Report()

    missing = set(live.migrations) - set(restored.migrations)
    unknown = set(restored.migrations) - set(live.migrations)
    after_backup = {
        key for key in missing if backup_time is not None and live.migrations[key] > backup_time
    }
    if unknown or missing - after_backup:
        names = sorted(f"{a}.{n}" for a, n in (missing - after_backup) | unknown)
        report.migrations = "differ: " + ", ".join(names)
        report.problems.append(f"migrations differ from live: {', '.join(names)}")
    elif after_backup:
        names = sorted(f"{a}.{n}" for a, n in after_backup)
        report.migrations = "ok (live is newer)"
        report.warnings.append(f"migrations applied on live after the backup: {', '.join(names)}")

    for table in sorted(live.counts):
        live_count = live.counts[table]
        restored_count = restored.counts.get(table)
        if live_count is None:
            continue  # not on live either (a table this code no longer has)
        if restored_count is None:
            result = "missing"
        else:
            allowed = max(min_diff, int(tolerance * live_count))
            if live_count - restored_count > allowed:
                result = "short"
            elif restored_count - live_count > allowed:
                result = "extra"
            else:
                result = "ok"
        report.tables.append(TableResult(table, live_count, restored_count, result))
        if result != "ok":
            report.problems.append(
                f"{table}: {result} (live {live_count}, restored {restored_count})"
            )

    report.content = restored.content
    for name, state in restored.content.items():
        if state.startswith("failed") or (state == "none" and live.content.get(name) == "ok"):
            report.problems.append(f"content {name}: {state} on the restored copy")
    return report
