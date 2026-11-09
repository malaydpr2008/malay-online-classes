"""Relevance check against the judged query set (slice 010, SC-001, SC-007, research R13).

    manage.py search_eval [--verbose] [--file search/eval/queries.yaml]

Each query passes when one of its expected paths is among the top 5 results of that path's kind
(what the search dialog shows per group). Gated categories need ≥ 90 %; `hinglish` is reported
only. `similar` checks suggestions on /answers/ask: paraphrases must be suggested (≥ 80 %),
unrelated questions must get nothing (≥ 90 %). Exits non-zero when a gate fails. Use it with the
real model (SEARCH_EMBEDDER=onnx).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser

from search import engine, related
from search.results import rows

GATED = ("english", "hindi", "typo", "question")
TOP = 5
GATE = 0.9
SIMILAR_FOUND_GATE = 0.8
SIMILAR_SILENT_GATE = 0.9
DEFAULT_FILE = Path(__file__).resolve().parents[2] / "eval" / "queries.yaml"
KIND_OF_PATH = {
    "courses": "course",
    "masterclass": "course",
    "answers": "question",
    "paths": "path",
}


def kind_of(path: str) -> str:
    parts = path.strip("/").split("/")
    if parts[0] == "courses" and len(parts) > 2:
        return "lesson"
    return KIND_OF_PATH[parts[0]]


class Command(BaseCommand):
    help = "Measure search relevance on the judged query set"

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--file", default=str(DEFAULT_FILE))
        parser.add_argument("--verbose", action="store_true", help="Print every miss")

    def handle(self, *args: Any, **options: Any) -> None:
        if settings.SEARCH["EMBEDDER"] != "onnx":
            self.stderr.write(
                f"warning: SEARCH_EMBEDDER is {settings.SEARCH['EMBEDDER']!r}, not onnx"
            )
        data = yaml.safe_load(Path(options["file"]).read_text(encoding="utf-8"))
        failed_gates: list[str] = []
        for category, queries in data.items():
            if category == "similar":
                failed_gates += self._similar(queries, options["verbose"])
                continue
            hits, misses = 0, []
            for item in queries:
                found = self._top_paths(str(item["q"]), {kind_of(p) for p in item["expect"]})
                if found & set(item["expect"]):
                    hits += 1
                else:
                    misses.append(f"  miss {item['q']!r}: got {sorted(found) or '-'}")
            rate = hits / len(queries)
            gated = category in GATED
            mark = ("PASS" if rate >= GATE else "FAIL") if gated else "info"
            self.stdout.write(f"{category:10} {hits:>3}/{len(queries):<3} {rate:6.0%}  {mark}")
            if options["verbose"] or (gated and rate < GATE):
                self.stdout.write("\n".join(misses))
            if gated and rate < GATE:
                failed_gates.append(category)
        if failed_gates:
            raise CommandError(f"below the gate: {', '.join(failed_gates)}")

    def _top_paths(self, query: str, kinds: set[str]) -> set[str]:
        outcome = engine.search(query, kinds=sorted(kinds))
        paths: set[str] = set()
        for kind in kinds:
            paths |= {row["path"] for row in rows(kind, outcome.keys(kind)[:TOP], "en")}
        return paths

    def _similar(self, queries: list[dict[str, Any]], verbose: bool) -> list[str]:
        found_ok = found_n = silent_ok = silent_n = 0
        lines = []
        for item in queries:
            keys = related.similar_questions(str(item["q"]))
            paths = {row["path"] for row in rows("question", keys, "en")}
            if item["expect"]:
                found_n += 1
                hit = bool(paths & set(item["expect"]))
                found_ok += hit
            else:
                silent_n += 1
                hit = not paths
                silent_ok += hit
            if not hit:
                lines.append(f"  miss {item['q']!r}: got {sorted(paths) or '-'}")
        failed = []
        for label, ok, n, gate in (
            ("similar", found_ok, found_n, SIMILAR_FOUND_GATE),
            ("unrelated", silent_ok, silent_n, SIMILAR_SILENT_GATE),
        ):
            rate = ok / n if n else 1.0
            mark = "PASS" if rate >= gate else "FAIL"
            self.stdout.write(f"{label:10} {ok:>3}/{n:<3} {rate:6.0%}  {mark}")
            if rate < gate:
                failed.append(label)
        if verbose or failed:
            self.stdout.write("\n".join(lines))
        return failed
