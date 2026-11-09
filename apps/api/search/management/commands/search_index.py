"""Staff tool for the search index (slice 010, FR-025): rebuild, embed, status, prune.

    manage.py search_index --rebuild [--kind lesson] [--embed]
    manage.py search_index --embed          # pending embeddings now (else the worker does it)
    manage.py search_index --status
    manage.py search_index --prune          # drop stale lexicon words

A rebuild upserts row by row (no truncation), so search keeps answering while it runs.
"""

from __future__ import annotations

from typing import Any

from django.core.management.base import BaseCommand, CommandParser

from search import indexing
from search.models import Kind


class Command(BaseCommand):
    help = "Rebuild, embed, report on or prune the search index"

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--rebuild", action="store_true", help="Re-index every public item")
        parser.add_argument("--embed", action="store_true", help="Compute pending embeddings now")
        parser.add_argument("--status", action="store_true", help="Counts per kind")
        parser.add_argument("--prune", action="store_true", help="Drop unused lexicon words")
        parser.add_argument("--kind", choices=[k.value for k in Kind], help="Limit --rebuild")

    def handle(self, *args: Any, **options: Any) -> None:
        did = False
        if options["rebuild"]:
            result = indexing.rebuild(options["kind"], progress=self.stdout.write)
            self.stdout.write(f"rebuilt: {result.indexed} indexed, {result.removed} removed")
            did = True
        if options["embed"]:
            written = indexing.embed_pending()
            self.stdout.write(f"embedded: {written}")
            did = True
        if options["prune"]:
            self.stdout.write(f"pruned: {indexing.prune()} lexicon words")
            did = True
        if options["status"] or not did:
            self._status()

    def _status(self) -> None:
        self.stdout.write(
            f"{'kind':10} {'documents':>9} {'embedded':>9} {'pending':>8} {'failed':>7}"
        )
        for kind, row in indexing.status().items():
            self.stdout.write(
                f"{kind:10} {row['documents']:>9} {row['embedded']:>9} "
                f"{row['pending']:>8} {row['failed']:>7}"
            )
