from django.apps import AppConfig


class DonationsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "donations"
    verbose_name = "Donations"

    def ready(self) -> None:
        from auditlog.registry import auditlog

        from . import signals  # noqa: F401  (wall changes refresh the website)
        from .models import DonationIntent

        # No donor text in the log (it may be removed later); only the review decisions
        auditlog.register(
            DonationIntent, include_fields=["amount_paise", "verified_at", "wall_approved_at"]
        )
