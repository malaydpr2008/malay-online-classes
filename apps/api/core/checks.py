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
        mfa_encryption_key=getattr(settings, "MFA_ENCRYPTION_KEY", ""),
        dummy_social=getattr(settings, "ENABLE_DUMMY_SOCIAL", False),
        email_backend=settings.EMAIL_BACKEND,
        cms_revalidate_secret=getattr(settings, "CMS_REVALIDATE_SECRET", ""),
    )
    return [Error(msg, id="moc.E001") for msg in messages]
