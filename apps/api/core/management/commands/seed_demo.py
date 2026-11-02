from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = (
        "Create or update the dev superuser from DEV_ADMIN_EMAIL / DEV_ADMIN_PASSWORD (idempotent)."
    )

    def handle(self, *args: object, **options: object) -> None:
        email = settings.DEV_ADMIN_EMAIL
        password = settings.DEV_ADMIN_PASSWORD
        if not email or not password:
            raise CommandError("Set DEV_ADMIN_EMAIL and DEV_ADMIN_PASSWORD in .env first.")
        User = get_user_model()
        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            User.objects.create_superuser(email=email, password=password)
            self.stdout.write(self.style.SUCCESS(f"created superuser {email.lower()}"))
            return
        user.is_staff = user.is_superuser = user.is_active = True
        user.set_password(password)
        user.save()
        self.stdout.write(self.style.SUCCESS(f"updated superuser {user.email}"))
