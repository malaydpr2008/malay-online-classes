from .base import *  # noqa: F403
from .base import INSTALLED_APPS as _BASE_APPS

DEBUG = False
SECRET_KEY = "test-only-secret-key-not-used-anywhere-else-0123456789"  # noqa: S105
ALLOWED_HOSTS = ["testserver", "localhost"]
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "KEY_PREFIX": "moc",
        "KEY_FUNCTION": "core.cache.make_key",
    }
}
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # fast tests only
TUSD_HOOK_SECRET = "test-hook-secret"  # noqa: S105
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
MFA_ENCRYPTION_KEY = "dGVzdC1vbmx5LWtleS1ub3Qtc2VjcmV0LTAxMjM0NTY="
EXPORTS_ROOT = "/tmp/moc-test-exports"  # noqa: S108
# no calls to a website from tests (cms/tests/test_revalidate.py sets its own)
CMS_REVALIDATE_SECRET = ""
# Tests drive the real social pipeline through allauth's dummy provider (never enabled in prod).
ENABLE_DUMMY_SOCIAL = True
_DUMMY = "allauth.socialaccount.providers.dummy"
INSTALLED_APPS = [*_BASE_APPS, _DUMMY] if _DUMMY not in _BASE_APPS else list(_BASE_APPS)
LEGAL_TERMS_VERSION = LEGAL_PRIVACY_VERSION = (
    "0.1"  # what the consent tests expect; no text hangs on it
)
VIDEO_FETCH_YOUTUBE_POSTERS = False  # no network from tests
TELEGRAM_FAKE = True  # tests never call Telegram (slice 020 R13)
TELEGRAM_BOT_TOKEN = "0:fake"  # noqa: S105
TELEGRAM_WEBHOOK_SECRET = "test-telegram-webhook-secret"  # noqa: S105
UPLOADS_ROOT = "/tmp/moc-test-uploads"  # noqa: S108
VIDEO_ORIGINALS_ROOT = "/tmp/moc-test-originals"  # noqa: S108
# Search (slice 010): deterministic fake vectors; `model`-marked tests switch to the real model
SEARCH = {**SEARCH, "EMBEDDER": "fake", "ON_COMMIT": False}
