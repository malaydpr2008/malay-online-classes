"""Monthly restore drill (slice 014, US5): compare a restored copy with the live database.

    python manage.py restore_check --target postgres://…/moc_restore_test [--json]
        [--tolerance 0.02] [--min-diff 5] [--backup-time 2026-12-01T02:30:00+05:30]

Both connections are read-only. Prints table names and counts only. Exit 0 pass, 1 fail, 2 cannot
connect. `--target-alias` compares with a configured database alias instead (tests).
"""

import json
import sys
from datetime import datetime
from typing import Any

import environ
from django.core.management.base import BaseCommand, CommandParser
from django.db import DatabaseError, connections

from core.restore import compare, snapshot

TARGET_ALIAS = "restore_check_target"


class Command(BaseCommand):
    help = "Compare a restored database copy with the live one (read-only, counts only)."

    def add_arguments(self, parser: CommandParser) -> None:
        target = parser.add_mutually_exclusive_group(required=True)
        target.add_argument("--target", help="Database URL of the restored copy")
        target.add_argument("--target-alias", help="A configured database alias (tests)")
        parser.add_argument("--json", action="store_true", help="Print the report as JSON")
        parser.add_argument("--tolerance", type=float, default=0.02)
        parser.add_argument("--min-diff", type=int, default=5)
        parser.add_argument(
            "--backup-time",
            type=datetime.fromisoformat,
            help="When the backup was taken: live migrations applied later only warn",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        alias = options["target_alias"] or self._connect(options["target"])
        self._read_only("default")
        try:
            live = snapshot("default")
            restored = snapshot(alias)
        except DatabaseError as exc:
            self.stderr.write(f"restore check: cannot read a database ({type(exc).__name__})")
            sys.exit(2)
        report = compare(
            live,
            restored,
            tolerance=options["tolerance"],
            min_diff=options["min_diff"],
            backup_time=options["backup_time"],
        )
        if options["json"]:
            self.stdout.write(json.dumps(report.as_dict(), indent=2))
        else:
            self._print(report)
        if not report.passed:
            sys.exit(1)

    def _connect(self, url: str) -> str:
        config = environ.Env.db_url_config(url)
        config.setdefault("OPTIONS", {}).update(
            {"connect_timeout": 5, "options": "-c default_transaction_read_only=on"}
        )
        connections.settings[TARGET_ALIAS] = {**connections["default"].settings_dict, **config}
        try:
            connections[TARGET_ALIAS].ensure_connection()
        except DatabaseError as exc:
            # never echo the URL: it holds the password
            self.stderr.write(f"restore check: cannot connect to the target ({type(exc).__name__})")
            sys.exit(2)
        return TARGET_ALIAS

    @staticmethod
    def _read_only(alias: str) -> None:
        connection = connections[alias]
        if not connection.in_atomic_block:  # tests run inside a transaction they roll back
            with connection.cursor() as cursor:
                cursor.execute("SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY")

    def _print(self, report: Any) -> None:
        self.stdout.write(f"{'table':<48} {'live':>9} {'restored':>9}  result")
        for t in report.tables:
            self.stdout.write(f"{t.table:<48} {_n(t.live):>9} {_n(t.restored):>9}  {t.result}")
        self.stdout.write(f"migrations: {report.migrations}")
        for name, state in report.content.items():
            self.stdout.write(f"content {name}: {state}")
        for warning in report.warnings:
            self.stdout.write(f"warning: {warning}")
        if report.passed:
            self.stdout.write("RESTORE CHECK: PASS")
        else:
            self.stdout.write(f"RESTORE CHECK: FAIL ({len(report.problems)} problems)")
            for problem in report.problems:
                self.stdout.write(f"  - {problem}")


def _n(value: int | None) -> str:
    return "-" if value is None else str(value)
