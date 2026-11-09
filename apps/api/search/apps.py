from django.apps import AppConfig


class SearchConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "search"
    verbose_name = "Search"

    def ready(self) -> None:
        from . import signals, tasks  # noqa: F401  (receivers; tasks wires indexing.on_pending)
