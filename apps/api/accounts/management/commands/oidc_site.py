"""Manage the sites that may use the shared sign-in (slice 026g, contracts/api-and-commands.md).

    manage.py oidc_site add community --name Community \\
        --redirect https://community.malayonlineclasses.in/api/v1/auth/oidc/callback/ \\
        --logout https://community.malayonlineclasses.in/ --secret-stdin
    manage.py oidc_site list | show <id> | set-secret <id> --secret-stdin | remove <id>

`add` is idempotent (it updates a site that exists). The secret is read from stdin, or generated
and printed once; it is stored hashed and never shown again. The owner's own sites skip the
"allow this site?" screen; `--outside` asks for it.
"""

from __future__ import annotations

import re
import secrets
import sys
from typing import Any

from allauth.idp.oidc.models import Client
from django.core.management.base import BaseCommand, CommandError, CommandParser

from accounts.oidc.sites import SCOPES, AddressError, check_address

SITE_ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,48}$")


class Command(BaseCommand):
    help = "Manage the sites that may use the shared sign-in (slice 026g)."

    def add_arguments(self, parser: CommandParser) -> None:
        sub = parser.add_subparsers(dest="action", required=True)
        add = sub.add_parser("add")
        add.add_argument("site_id")
        add.add_argument("--name", required=True)
        add.add_argument("--redirect", action="append", required=True)
        add.add_argument("--logout", action="append", default=[])
        add.add_argument("--outside", action="store_true", help="not the owner's: ask for consent")
        add.add_argument("--secret-stdin", action="store_true")
        sub.add_parser("list")
        show = sub.add_parser("show")
        show.add_argument("site_id")
        reset = sub.add_parser("set-secret")
        reset.add_argument("site_id")
        reset.add_argument("--secret-stdin", action="store_true")
        remove = sub.add_parser("remove")
        remove.add_argument("site_id")

    def handle(self, *args: Any, **options: Any) -> None:
        getattr(self, "do_" + options["action"].replace("-", "_"))(options)

    # ── actions ──────────────────────────────────────────────────────────────────────────────

    def do_add(self, options: dict[str, Any]) -> None:
        site_id = self._site_id(options["site_id"])
        try:
            redirects = [check_address(u) for u in options["redirect"]]
            logouts = [check_address(u) for u in options["logout"]]
        except AddressError as error:
            raise CommandError(str(error)) from error
        client = Client.objects.filter(id=site_id).first()
        created = client is None
        if client is None:
            client = Client(id=site_id)
        client.name = options["name"]
        client.type = Client.Type.CONFIDENTIAL
        client.skip_consent = not options["outside"]
        client.set_scopes(SCOPES)
        # Sites check the member is still allowed in with the refresh grant (community spec 007).
        client.set_grant_types(
            [Client.GrantType.AUTHORIZATION_CODE, Client.GrantType.REFRESH_TOKEN]
        )
        client.set_response_types(["code"])
        client.set_redirect_uris(redirects)
        client.set_post_logout_redirect_uris(logouts)
        printed = None
        if options["secret_stdin"]:
            secret = self._read_secret()
            if created or not client.check_secret(secret):
                client.set_secret(secret)
        elif created:
            printed = secrets.token_urlsafe(32)
            client.set_secret(printed)
        client.save()
        self.stdout.write(f"{'added' if created else 'updated'}: {site_id}")
        if printed:
            self.stdout.write(f"secret (shown once): {printed}")

    def do_list(self, options: dict[str, Any]) -> None:
        for client in Client.objects.order_by("id"):
            consent = "no consent screen" if client.skip_consent else "asks consent"
            self.stdout.write(f"{client.id}\t{client.name}\t{consent}")

    def do_show(self, options: dict[str, Any]) -> None:
        client = self._client(options["site_id"])
        self.stdout.write(f"id: {client.id}\nname: {client.name}")
        self.stdout.write(f"consent screen: {'no' if client.skip_consent else 'yes'}")
        for uri in client.get_redirect_uris():
            self.stdout.write(f"return address: {uri}")
        for uri in client.get_post_logout_redirect_uris():
            self.stdout.write(f"after sign-out: {uri}")

    def do_set_secret(self, options: dict[str, Any]) -> None:
        client = self._client(options["site_id"])
        if options["secret_stdin"]:
            client.set_secret(self._read_secret())
            printed = None
        else:
            printed = secrets.token_urlsafe(32)
            client.set_secret(printed)
        client.save(update_fields=["secret"])
        self.stdout.write(f"secret changed: {client.id}")
        if printed:
            self.stdout.write(f"secret (shown once): {printed}")

    def do_remove(self, options: dict[str, Any]) -> None:
        client = self._client(options["site_id"])
        client.delete()
        self.stdout.write(f"removed: {options['site_id']}")

    # ── helpers ──────────────────────────────────────────────────────────────────────────────

    def _site_id(self, value: str) -> str:
        if not SITE_ID.match(value):
            raise CommandError("the site id is 2 to 49 lower-case letters, digits or '-'")
        return value

    def _client(self, site_id: str) -> Client:
        client = Client.objects.filter(id=site_id).first()
        if client is None:
            raise CommandError(f"no such site: {site_id}")
        return client

    def _read_secret(self) -> str:
        secret = sys.stdin.readline().strip()
        if len(secret) < 32:
            raise CommandError("the secret must be at least 32 characters (read from stdin)")
        return secret
