"""Pure validation of production settings.

No Django imports, so prod.py can use it while settings are still loading.
"""

import base64
import binascii

MIN_SECRET_KEY_LENGTH = 50
MIN_REVALIDATE_SECRET_LENGTH = 32
INSECURE_EMAIL_BACKENDS = ("console", "locmem", "dummy", "filebased")


def _is_fernet_key(key: str) -> bool:
    try:
        return len(base64.urlsafe_b64decode(key.encode())) == 32
    except (binascii.Error, ValueError):
        return False


def production_settings_errors(
    *,
    debug: bool,
    secret_key: str,
    allowed_hosts: list[str],
    mfa_encryption_key: str,
    dummy_social: bool,
    email_backend: str,
    cms_revalidate_secret: str,
    allow_test_features: bool = False,
) -> list[str]:
    """Errors that must stop a production(-like) server from starting.

    `allow_test_features` is True only in config/settings/ci.py (the CI stack): it permits the
    dummy social provider and a mail catcher, never weak secrets or DEBUG.
    """
    errors: list[str] = []
    if debug:
        errors.append("DEBUG must be False in production (DJANGO_DEBUG).")
    if (
        not secret_key
        or len(secret_key) < MIN_SECRET_KEY_LENGTH
        or secret_key.startswith("django-insecure")
    ):
        errors.append(
            f"SECRET_KEY must be a random value of at least {MIN_SECRET_KEY_LENGTH} "
            "characters (DJANGO_SECRET_KEY)."
        )
    if not allowed_hosts:
        errors.append("ALLOWED_HOSTS must not be empty (DJANGO_ALLOWED_HOSTS).")
    if not _is_fernet_key(mfa_encryption_key):
        errors.append(
            "MFA_ENCRYPTION_KEY must be a Fernet key (it encrypts staff 2FA secrets); "
            "see specs/001-accounts-auth/contracts/env.md."
        )
    if len(cms_revalidate_secret) < MIN_REVALIDATE_SECRET_LENGTH:
        errors.append(
            "CMS_REVALIDATE_SECRET must be a random value of at least "
            f"{MIN_REVALIDATE_SECRET_LENGTH} characters (it authenticates CMS -> web updates)."
        )
    if not allow_test_features:
        if dummy_social:
            errors.append("ENABLE_DUMMY_SOCIAL must be false in production (test-only provider).")
        if any(name in email_backend for name in INSECURE_EMAIL_BACKENDS):
            errors.append(
                f"EMAIL_URL must point to a real SMTP service in production (got {email_backend})."
            )
    return errors
