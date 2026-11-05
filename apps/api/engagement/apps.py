from django.apps import AppConfig


class EngagementConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "engagement"

    def ready(self) -> None:
        from auditlog.registry import auditlog

        from . import signals  # noqa: F401
        from .models import Comment

        # No text: erasing a comment truly erases it (research R15)
        auditlog.register(Comment, include_fields=["state", "is_pinned", "is_instructor_answer"])
