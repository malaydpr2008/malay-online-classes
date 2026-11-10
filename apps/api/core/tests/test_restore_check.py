"""Slice 014 (US5, SC-007; contract specs/014-production-ops/contracts/restore-check.md).

A snapshot reads one database (migrations, row counts per table, content reads); `compare` judges a
restored copy's snapshot against live's. The tests take a snapshot of the test database, damage it
in one way, take another and compare, so the real SQL and the rules are both exercised.
"""

import json
from datetime import timedelta
from io import StringIO
from unittest import mock

import pytest
from django.core.management import call_command
from django.db import OperationalError, connection
from django.utils import timezone

from accounts.models import User
from core.restore import compare, snapshot

pytestmark = pytest.mark.django_db


def _users(count: int) -> None:
    """Add learners until there are `count`."""
    for n in range(User.objects.count(), count):
        User.objects.create_user(
            email=f"learner{n}.private@example.com", password="x", full_name="Asha Private"
        )


def _drop_newest_migration() -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            "DELETE FROM django_migrations WHERE id = (SELECT max(id) FROM django_migrations)"
        )


def test_an_identical_copy_passes():
    _users(5)
    report = compare(snapshot("default"), snapshot("default"))
    assert report.passed, report.problems
    assert any(t.table == "accounts_user" and t.live == 5 for t in report.tables)


def test_small_drift_since_the_backup_is_tolerated():
    _users(10)
    restored = snapshot("default")
    _users(12)  # 2 sign-ups after the backup: within max(5, 2%)
    assert compare(snapshot("default"), restored).passed


def test_missing_rows_fail():
    _users(20)
    restored = snapshot("default")
    _users(30)
    report = compare(snapshot("default"), restored)
    assert not report.passed
    assert any(t.table == "accounts_user" and t.result == "short" for t in report.tables)


def test_a_missing_table_fails():
    live = snapshot("default")
    with connection.cursor() as cursor:
        cursor.execute("DROP TABLE engagement_like CASCADE")
    report = compare(live, snapshot("default"))
    assert not report.passed
    assert any(t.table == "engagement_like" and t.result == "missing" for t in report.tables)


def test_an_older_migration_state_fails():
    live = snapshot("default")
    _drop_newest_migration()
    report = compare(live, snapshot("default"))
    assert not report.passed
    assert any("migration" in p for p in report.problems)


def test_migrations_applied_after_the_backup_are_only_a_warning():
    backup_time = timezone.now()
    with connection.cursor() as cursor:
        cursor.execute(
            "UPDATE django_migrations SET applied = %s "
            "WHERE id = (SELECT max(id) FROM django_migrations)",
            [backup_time + timedelta(hours=1)],
        )
    live = snapshot("default")
    _drop_newest_migration()
    report = compare(live, snapshot("default"), backup_time=backup_time)
    assert report.passed, report.problems
    assert report.warnings


def test_the_command_prints_counts_only():
    _users(3)
    out = StringIO()
    call_command("restore_check", "--target-alias", "default", stdout=out)
    text = out.getvalue()
    assert "RESTORE CHECK: PASS" in text
    assert "accounts_user" in text
    assert "private@example.com" not in text and "Asha" not in text


def test_the_command_json_shape():
    out = StringIO()
    call_command("restore_check", "--target-alias", "default", "--json", stdout=out)
    report = json.loads(out.getvalue())
    assert report["result"] == "PASS"
    assert set(report) >= {"result", "problems", "warnings", "migrations", "tables", "content"}
    assert {"table", "live", "restored", "result"} <= set(report["tables"][0])


def test_an_unreachable_target_exits_2_without_echoing_the_url():
    err = StringIO()
    with (
        mock.patch(
            "django.db.backends.base.base.BaseDatabaseWrapper.ensure_connection",
            side_effect=OperationalError("connection refused"),
        ),
        pytest.raises(SystemExit) as exit_,
    ):
        call_command(
            "restore_check",
            "--target",
            "postgres://nobody:wrong@127.0.0.1:1/none",
            stdout=StringIO(),
            stderr=err,
        )
    assert exit_.value.code == 2
    assert "wrong" not in err.getvalue()  # the password in the URL
