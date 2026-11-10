"""Can this image run against this database? (slice 014, research R11)

`just rollback <tag>` runs `migration_state --check-runnable` with the older image first: if
the database has migrations that image doesn't contain (a newer release applied them), old code
would meet a schema it doesn't know, so the rollback is refused and the runbook says to restore
the pre-deploy backup instead.
"""

import sys
from typing import Any

from django.core.management.base import BaseCommand, CommandParser
from django.db import connection
from django.db.migrations.loader import MigrationLoader


class Command(BaseCommand):
    help = "List applied migrations this code doesn't have; --check-runnable exits 1 if any."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--check-runnable",
            action="store_true",
            help="Exit 1 when the database is ahead of this code",
        )

    def handle(self, *args: Any, check_runnable: bool = False, **options: Any) -> None:
        loader = MigrationLoader(connection, ignore_no_migrations=True)
        known = set(loader.disk_migrations)
        unknown = sorted(set(loader.applied_migrations) - known)
        if not unknown:
            self.stdout.write("migrations: runnable (the database has nothing this code lacks)")
            return
        self.stdout.write("migrations: the database is ahead of this code:")
        for app, name in unknown:
            self.stdout.write(f"  {app}.{name}")
        if check_runnable:
            self.stderr.write("not runnable: restore the pre-deploy backup instead (runbook)")
            sys.exit(1)
