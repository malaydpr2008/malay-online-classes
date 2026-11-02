from .base import *  # noqa: F403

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
