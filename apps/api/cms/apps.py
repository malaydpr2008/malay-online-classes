from django.apps import AppConfig


class CmsConfig(AppConfig):
    name = "cms"
    verbose_name = "CMS"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self) -> None:
        from auditlog.registry import auditlog

        from . import signals  # noqa: F401  (publish/save → web revalidation)
        from .models import SiteSettings

        # Changing the UPI ID redirects donations: record who changed it and from what
        # (slice 009, constitution VI)
        auditlog.register(
            SiteSettings,
            include_fields=["upi_vpa", "upi_payee_name", "upi_note", "upi_prefill_amounts"],
        )
