from django.apps import AppConfig


class SetuConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "setu"
    verbose_name = "Vidya Setu"

    def ready(self) -> None:
        from auditlog.registry import auditlog

        from telegram import access as telegram_access

        from .access import needs_telegram
        from .models import Institute, SetuSettings

        # Whoever applies for an institute or works in one may connect Telegram (research R5)
        telegram_access.also_for(needs_telegram)
        # What the owner decides. What happens inside an institute is in its own `Record`.
        auditlog.register(SetuSettings)
        auditlog.register(Institute, include_fields=["status", "name"])
