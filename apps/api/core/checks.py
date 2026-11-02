from typing import Any

from django.conf import settings
from django.core.checks import CheckMessage, Error, register

from config.settings.guards import production_settings_errors


@register()
def check_production_settings(app_configs: Any, **kwargs: Any) -> list[CheckMessage]:
    if not getattr(settings, "MOC_ENFORCE_PROD_CHECKS", False):
        return []
    messages = production_settings_errors(
        debug=settings.DEBUG,
        secret_key=settings.SECRET_KEY,
        allowed_hosts=list(settings.ALLOWED_HOSTS),
    )
    return [Error(msg, id="moc.E001") for msg in messages]
