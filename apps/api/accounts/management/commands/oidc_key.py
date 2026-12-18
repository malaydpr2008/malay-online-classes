"""Make a value for OIDC_PRIVATE_KEYS, the shared sign-in's signing keys (slice 026g, research R9).

    manage.py oidc_key new              # one new key
    manage.py oidc_key new --from-env   # the keys in use plus a new one (rotation)

It prints the value (base64 of a JSON list) and writes no file. Rotation: put the printed value in
the secrets file and redeploy; once the old key's tokens have expired (an hour), remove it with
`--drop-before <ISO time>`.
"""

from __future__ import annotations

import base64
import json
from datetime import UTC, datetime
from typing import Any

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser


def new_pem() -> str:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()


def encode(keys: list[dict[str, Any]]) -> str:
    return base64.b64encode(json.dumps(keys).encode()).decode()


class Command(BaseCommand):
    help = "Print a new OIDC_PRIVATE_KEYS value (slice 026g)."

    def add_arguments(self, parser: CommandParser) -> None:
        sub = parser.add_subparsers(dest="action", required=True)
        new = sub.add_parser("new")
        new.add_argument("--from-env", action="store_true", help="keep the keys in use")
        new.add_argument("--drop-before", help="leave out keys issued before this ISO time")

    def handle(self, *args: Any, **options: Any) -> None:
        keys: list[dict[str, Any]] = []
        if options["from_env"]:
            if not getattr(settings, "OIDC_PRIVATE_KEYS_RAW", ""):
                raise CommandError("OIDC_PRIVATE_KEYS is not set here")
            keys = list(settings.IDP_OIDC_PRIVATE_KEYS)
        if options.get("drop_before"):
            limit = options["drop_before"]
            keys = [k for k in keys if str(k.get("issued_at", "")) >= limit]
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        keys.append({"pem": new_pem(), "issued_at": now})
        self.stdout.write(encode(keys))
