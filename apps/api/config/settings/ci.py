"""Production-like settings for the CI stack (infra/docker/compose.ci.yml) — never for real users.

Same hardening and secret checks as prod, but allows the test-only features E2E needs: the dummy
social provider and the Mailpit mail catcher. CI serves plain http://127.0.0.1, so cookies can't
be `Secure` there.
"""

from typing import cast

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import (
    ACCOUNT_RATE_LIMITS,
    ALLOWED_HOSTS,
    CACHES,
    CELERY_BROKER_URL,
    CMS_REVALIDATE_SECRET,
    CSRF_TRUSTED_ORIGINS,
    DEFAULT_FROM_EMAIL,
    EMAIL_BACKEND,
    EMAIL_HOST,
    ENABLE_DUMMY_SOCIAL,
    MFA_ENCRYPTION_KEY,
    REST_FRAMEWORK,
    SECRET_KEY,
    SITE_URL,
    TUSD_HOOK_SECRET,
)
from .guards import production_settings_errors
from .hardening import *  # noqa: F403

DEBUG = False
MOC_ENFORCE_PROD_CHECKS = False
YOUTUBE_FIXTURES = True  # E2E syncs the recorded playlist; never a real key in CI (007a R2)
# E2E plays Telegram, posting updates to the webhook with this secret (020 R13)
TELEGRAM_FAKE = True
# E2E signs in through the fake requesting site /accounts/test-site/ (slice 026g)
OIDC_TEST_SITE = True
TELEGRAM_BOT_TOKEN = "0:fake"  # noqa: S105  (not a token: the fake never calls Telegram)
TELEGRAM_WEBHOOK_SECRET = "ci-only-telegram-webhook-secret"  # noqa: S105
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
# Every E2E sign-up comes from one IP, in two browsers. Production keeps base.py's 20/h.
ACCOUNT_RATE_LIMITS = {**ACCOUNT_RATE_LIMITS, "signup": "500/h/ip"}
# Every E2E donation report comes from one IP too (slice 009). Production keeps base.py's 5/hour;
# the "try again later" path is tested with a stubbed 429.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_THROTTLE_RATES": {
        **cast(dict[str, str], REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]),
        "donation": "500/hour",
        # E2E typing and `just search-load` come from one IP (slice 010); production keeps 120/min
        "search": "6000/min",
        "search_similar": "600/min",
        "telegram_code": "500/hour",  # slice 020
    },
}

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
    allow_test_features=True,
)
if _errors:
    raise ImproperlyConfigured("Unsafe CI settings:\n- " + "\n- ".join(_errors))
