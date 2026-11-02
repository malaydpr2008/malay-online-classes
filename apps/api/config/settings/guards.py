"""Pure validation of production settings.

No Django imports, so prod.py can use it while settings are still loading.
"""

MIN_SECRET_KEY_LENGTH = 50


def production_settings_errors(
    *, debug: bool, secret_key: str, allowed_hosts: list[str]
) -> list[str]:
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
    return errors
