from django.apps import AppConfig


class QaConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "qa"
    verbose_name = "Video Q&A"

    def ready(self) -> None:
        from auditlog.registry import auditlog

        from . import signals  # noqa: F401
        from .models import QuestionSuggestion

        # No title or details: a purge truly erases what the learner wrote (research R16)
        auditlog.register(
            QuestionSuggestion,
            include_fields=["status", "decline_reason", "question", "credit_consent"],
        )
