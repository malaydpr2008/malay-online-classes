"""Demo seeds never touch production (slice 014, FR-024): production uses `setup_site` instead."""

from django.conf import settings
from django.core.management.base import CommandError


def refuse_in_production(command: str) -> None:
    if getattr(settings, "MOC_ENFORCE_PROD_CHECKS", False):
        raise CommandError(
            f"{command} adds demo data and never runs in production (use setup_site)"
        )
