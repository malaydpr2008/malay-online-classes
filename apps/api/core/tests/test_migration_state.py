"""Slice 014 (research R11): refuse a rollback when the database is ahead of the image."""

import pytest
from django.core.management import call_command
from django.db import connection
from django.db.migrations.recorder import MigrationRecorder

pytestmark = pytest.mark.django_db


def test_matching_state_is_runnable(capsys):
    call_command("migration_state", "--check-runnable")
    assert "runnable" in capsys.readouterr().out


def test_an_applied_migration_unknown_to_the_code_blocks_the_rollback(capsys):
    MigrationRecorder(connection).record_applied("courses", "9999_from_a_newer_release")
    with pytest.raises(SystemExit) as exit_info:
        call_command("migration_state", "--check-runnable")
    assert exit_info.value.code == 1
    out = capsys.readouterr()
    assert "courses.9999_from_a_newer_release" in out.out + out.err


def test_without_the_flag_it_only_reports(capsys):
    MigrationRecorder(connection).record_applied("courses", "9999_from_a_newer_release")
    call_command("migration_state")
    assert "courses.9999_from_a_newer_release" in capsys.readouterr().out
