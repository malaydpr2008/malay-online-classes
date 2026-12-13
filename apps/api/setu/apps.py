from django.apps import AppConfig


class SetuConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "setu"
    verbose_name = "Shreeji Tutorials"

    def ready(self) -> None:
        from auditlog.registry import auditlog
        from django.contrib.auth import get_user_model
        from django.db.models.signals import pre_delete

        from core import verify
        from telegram import access as telegram_access

        from . import documents
        from .access import needs_telegram
        from .models import Institute, SetuSettings
        from .privacy import on_account_deletion

        # Whoever applies for an institute or works in one may connect Telegram (research R5)
        telegram_access.also_for(needs_telegram)
        # What the owner decides. What happens inside an institute is in its own `Record`.
        auditlog.register(SetuSettings)
        auditlog.register(Institute, include_fields=["status", "name"])
        # However an account is deleted (by the member, by staff, by the purge)
        pre_delete.connect(
            on_account_deletion, sender=get_user_model(), dispatch_uid="setu-account-deletion"
        )
        # The public check of printed papers (slice 026, research R3)
        verify.register(documents.check)
