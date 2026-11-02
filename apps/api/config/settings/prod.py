from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import ALLOWED_HOSTS, SECRET_KEY, env
from .guards import production_settings_errors

DEBUG = env.bool("DJANGO_DEBUG", default=False)
MOC_ENFORCE_PROD_CHECKS = True

# Refuse to start at all with unsafe settings (FR-008); `manage.py check` reports the same errors.
_errors = production_settings_errors(
    debug=DEBUG, secret_key=SECRET_KEY, allowed_hosts=ALLOWED_HOSTS
)
if _errors:
    raise ImproperlyConfigured("Unsafe production settings:\n- " + "\n- ".join(_errors))

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"
