from django.apps import AppConfig


class TelegramConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "telegram"
    verbose_name = "Telegram"

    def ready(self) -> None:
        from auditlog.registry import auditlog

        from .models import TelegramSettings

        # Who opened Telegram to all members (020 FR-022). Members' connections are not
        # audit-logged: they are the member's own data, and their consents are the record.
        auditlog.register(TelegramSettings)
