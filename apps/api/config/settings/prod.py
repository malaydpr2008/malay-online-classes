from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import (
    ALLOWED_HOSTS,
    CACHES,
    CELERY_BROKER_URL,
    CMS_REVALIDATE_SECRET,
    CSRF_TRUSTED_ORIGINS,
    DEFAULT_FROM_EMAIL,
    EMAIL_BACKEND,
    EMAIL_HOST,
    ENABLE_DUMMY_SOCIAL,
    IDP_OIDC_PRIVATE_KEYS,
    MFA_ENCRYPTION_KEY,
    OIDC_TEST_KEY_FILE,
    OIDC_TEST_SITE,
    SECRET_KEY,
    SITE_URL,
    TUSD_HOOK_SECRET,
    env,
)
from .guards import production_settings_errors
from .hardening import *  # noqa: F403
from .hardening import CSRF_COOKIE_SECURE, SESSION_COOKIE_SECURE

DEBUG = env.bool("DJANGO_DEBUG", default=False)
REQUIRE_RAQM = env.bool("REQUIRE_RAQM", default=True)  # the image installs libraqm0 (008 R1)
MOC_ENFORCE_PROD_CHECKS = True
YOUTUBE_FIXTURES = False  # recorded YouTube responses never run for real users (007a R2)
TELEGRAM_FAKE = False  # real members, real Telegram (020 FR-021)

# Refuse to start at all with unsafe settings (FR-008); `manage.py check` reports the same errors.
_errors = production_settings_errors(
    debug=DEBUG,
    secret_key=SECRET_KEY,
    allowed_hosts=ALLOWED_HOSTS,
    mfa_encryption_key=MFA_ENCRYPTION_KEY,
    dummy_social=ENABLE_DUMMY_SOCIAL,
    email_backend=EMAIL_BACKEND,
    cms_revalidate_secret=CMS_REVALIDATE_SECRET,
    email_host=EMAIL_HOST,
    default_from_email=DEFAULT_FROM_EMAIL,
    site_url=SITE_URL,
    csrf_trusted_origins=CSRF_TRUSTED_ORIGINS,
    tusd_hook_secret=TUSD_HOOK_SECRET,
    cache_url=CACHES["default"]["LOCATION"],
    celery_broker_url=CELERY_BROKER_URL,
    session_cookie_secure=SESSION_COOKIE_SECURE,
    csrf_cookie_secure=CSRF_COOKIE_SECURE,
    oidc_private_keys=IDP_OIDC_PRIVATE_KEYS,
    oidc_test_key_pem=OIDC_TEST_KEY_FILE.read_text(),
    oidc_test_site=OIDC_TEST_SITE,
)
if _errors:
    raise ImproperlyConfigured("Unsafe production settings:\n- " + "\n- ".join(_errors))
