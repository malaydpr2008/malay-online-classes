from django.apps import AppConfig


class YtsyncConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "ytsync"
    verbose_name = "YouTube sync"

    def ready(self) -> None:
        from . import signals  # noqa: F401
