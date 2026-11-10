from allauth.account.models import EmailAddress
from django.conf import settings
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError

from accounts import roles
from accounts.models import User
from core.seeding import refuse_in_production


class Command(BaseCommand):
    help = (
        "Create or update the dev Super Admin from DEV_ADMIN_EMAIL / DEV_ADMIN_PASSWORD "
        "(idempotent). The admin asks them to set up 2FA on first visit."
    )

    def handle(self, *args: object, **options: object) -> None:
        refuse_in_production("seed_demo")
        email = settings.DEV_ADMIN_EMAIL
        password = settings.DEV_ADMIN_PASSWORD
        if not email or not password:
            raise CommandError("Set DEV_ADMIN_EMAIL and DEV_ADMIN_PASSWORD in .env first.")
        user = User.objects.filter(email__iexact=email).first()
        created = user is None
        if user is None:
            user = User.objects.create_user(email=email, password=password)
        else:
            user.is_active = True
            user.deletion_scheduled_for = None
            user.set_password(password)
            user.save()
        # verified, so sign-in doesn't stop at the email code step
        EmailAddress.objects.update_or_create(
            user=user, email=user.email, defaults={"verified": True, "primary": True}
        )
        # flags follow roles (accounts.roles.sync_flags): grant the role, never set is_superuser
        user.groups.add(Group.objects.get(name=roles.SUPER_ADMIN))
        verb = "created" if created else "updated"
        self.stdout.write(self.style.SUCCESS(f"{verb} Super Admin {user.email}"))
