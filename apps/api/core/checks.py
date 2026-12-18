from typing import Any

from django.conf import settings
from django.core.checks import CheckMessage, Error, register

from config.settings.guards import production_settings_errors


def _test_key_pem() -> str | None:
    path = getattr(settings, "OIDC_TEST_KEY_FILE", None)
    return path.read_text() if path and path.exists() else None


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
        email_host=getattr(settings, "EMAIL_HOST", None),
        default_from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
        site_url=getattr(settings, "SITE_URL", None),
        csrf_trusted_origins=list(getattr(settings, "CSRF_TRUSTED_ORIGINS", [])),
        tusd_hook_secret=getattr(settings, "TUSD_HOOK_SECRET", None),
        cache_url=settings.CACHES["default"].get("LOCATION"),
        celery_broker_url=getattr(settings, "CELERY_BROKER_URL", None),
        session_cookie_secure=settings.SESSION_COOKIE_SECURE,
        csrf_cookie_secure=settings.CSRF_COOKIE_SECURE,
        oidc_private_keys=list(getattr(settings, "IDP_OIDC_PRIVATE_KEYS", [])),
        oidc_test_key_pem=_test_key_pem(),
        oidc_test_site=getattr(settings, "OIDC_TEST_SITE", False),
    )
    return [Error(msg, id="moc.E001") for msg in messages]
