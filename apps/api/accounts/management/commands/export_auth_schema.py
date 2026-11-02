import json
from pathlib import Path
from typing import Any

from allauth.headless.spec.internal.schema import get_schema
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Write allauth's headless OpenAPI document (sorted, deterministic) to a JSON file."

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument("--file", required=True)

    def handle(self, *args: Any, **options: Any) -> None:
        schema = get_schema()
        Path(options["file"]).write_text(
            json.dumps(schema, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        self.stdout.write(f"wrote {options['file']}")
