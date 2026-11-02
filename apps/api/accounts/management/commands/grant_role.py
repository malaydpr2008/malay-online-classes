"""Grant (or revoke) a role from the command line, e.g. to bootstrap the first Super Admin.

    python manage.py grant_role owner@example.com "Super Admin"
    python manage.py grant_role teacher@example.com Teacher --revoke

Goes through the same group signals as the admin: flags are synced and the change is audited.
"""

from typing import Any

from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError, CommandParser

from accounts import roles
from accounts.models import User


class Command(BaseCommand):
    help = "Grant or revoke a role (Django group) for a user."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("email")
        parser.add_argument("role", choices=roles.ALL_ROLES)
        parser.add_argument("--revoke", action="store_true")

    def handle(self, *args: Any, **options: Any) -> None:
        user = User.objects.filter(email__iexact=options["email"]).first()
        if user is None:
            raise CommandError(f"No user with email {options['email']}.")
        group = Group.objects.get(name=options["role"])
        try:
            if options["revoke"]:
                user.groups.remove(group)
            else:
                user.groups.add(group)
        except roles.RoleError as exc:
            raise CommandError(str(exc)) from exc
        verb = "revoked from" if options["revoke"] else "granted to"
        self.stdout.write(self.style.SUCCESS(f"{group.name} {verb} {user.email}"))
