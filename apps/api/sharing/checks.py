"""Preview cards need Raqm (HarfBuzz shaping) to draw Hindi correctly (research R1).

Production and CI images install `libraqm0`; without it, Devanagari vowel signs and conjuncts are
drawn in the wrong order. Missing Raqm is an error where `REQUIRE_RAQM` is set (production, CI
tests) and a warning elsewhere.
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.checks import Error, Warning, register


def raqm_available() -> bool:
    from PIL import features

    return bool(features.check("raqm"))


@register()
def check_raqm(app_configs: Any = None, **kwargs: Any) -> list[Any]:
    if raqm_available():
        return []
    message = "Pillow has no Raqm layout: Hindi preview cards would be drawn wrongly."
    hint = "Install the system package libraqm0 (see apps/api/Dockerfile)."
    if getattr(settings, "REQUIRE_RAQM", False):
        return [Error(message, hint=hint, id="sharing.E001")]
    return [Warning(message, hint=hint, id="sharing.W001")]
