from django.apps import AppConfig


class InstituteConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "institute"
    verbose_name = "Institute"

    def ready(self) -> None:
        from . import signals  # noqa: F401  (partner record changes refresh the website)
