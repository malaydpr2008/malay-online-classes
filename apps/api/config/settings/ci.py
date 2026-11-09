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
    CMS_REVALIDATE_SECRET,
    EMAIL_BACKEND,
    ENABLE_DUMMY_SOCIAL,
    MFA_ENCRYPTION_KEY,
    REST_FRAMEWORK,
    SECRET_KEY,
)
from .guards import production_settings_errors
from .hardening import *  # noqa: F403

DEBUG = False
MOC_ENFORCE_PROD_CHECKS = False
YOUTUBE_FIXTURES = True  # E2E syncs the recorded playlist; never a real key in CI (007a R2)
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
    allow_test_features=True,
)
if _errors:
    raise ImproperlyConfigured("Unsafe CI settings:\n- " + "\n- ".join(_errors))
