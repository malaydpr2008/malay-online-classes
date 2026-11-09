from django.apps import AppConfig


class SharingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "sharing"
    verbose_name = "Sharing & SEO"

    def ready(self) -> None:
        from . import checks  # noqa: F401  (registers the Raqm system check)
