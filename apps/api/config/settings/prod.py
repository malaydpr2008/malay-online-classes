from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import (
    ALLOWED_HOSTS,
    CMS_REVALIDATE_SECRET,
    EMAIL_BACKEND,
    ENABLE_DUMMY_SOCIAL,
    MFA_ENCRYPTION_KEY,
    SECRET_KEY,
    env,
)
from .guards import production_settings_errors
from .hardening import *  # noqa: F403

DEBUG = env.bool("DJANGO_DEBUG", default=False)
REQUIRE_RAQM = env.bool("REQUIRE_RAQM", default=True)  # the image installs libraqm0 (008 R1)
MOC_ENFORCE_PROD_CHECKS = True
YOUTUBE_FIXTURES = False  # recorded YouTube responses never run for real users (007a R2)

# Refuse to start at all with unsafe settings (FR-008); `manage.py check` reports the same errors.
_errors = production_settings_errors(
    debug=DEBUG,
    secret_key=SECRET_KEY,
    allowed_hosts=ALLOWED_HOSTS,
    mfa_encryption_key=MFA_ENCRYPTION_KEY,
    dummy_social=ENABLE_DUMMY_SOCIAL,
    email_backend=EMAIL_BACKEND,
    cms_revalidate_secret=CMS_REVALIDATE_SECRET,
)
if _errors:
    raise ImproperlyConfigured("Unsafe production settings:\n- " + "\n- ".join(_errors))
