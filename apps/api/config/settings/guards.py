"""Pure validation of production settings.

No Django imports, so prod.py can use it while settings are still loading.
"""

import base64
import binascii
from email.utils import parseaddr
from urllib.parse import urlsplit

MIN_SECRET_KEY_LENGTH = 50
MIN_REVALIDATE_SECRET_LENGTH = 32
INSECURE_EMAIL_BACKENDS = ("console", "locmem", "dummy", "filebased")
# Mail hosts that never deliver to a real inbox (slice 014, FR-019)
TEST_MAIL_HOSTS = ("mailpit", "localhost", "127.0.0.1", "::1")


def _is_test_mail_host(host: str) -> bool:
    host = host.strip().lower()
    return host in TEST_MAIL_HOSTS or host.endswith(".local")


def _sender_on_site_domain(sender: str, site_url: str) -> bool:
    """The sender's domain is the site's host or a parent of it (www.x.in → x.in)."""
    address = parseaddr(sender)[1].lower()
    domain = address.rpartition("@")[2]
    host = (urlsplit(site_url).hostname or "").lower()
    if not domain or not host or domain.endswith(".local"):
        return False
    return host == domain or host.endswith("." + domain)


def _redis_has_password(url: str) -> bool:
    return bool(urlsplit(url).password)


def _production_only_errors(
    *,
    email_host: str | None,
    default_from_email: str | None,
    site_url: str | None,
    csrf_trusted_origins: list[str] | None,
    cache_url: str | None,
    celery_broker_url: str | None,
    session_cookie_secure: bool | None,
    csrf_cookie_secure: bool | None,
    oidc_private_keys: list[dict] | None = None,
    oidc_test_key_pem: str | None = None,
    oidc_test_site: bool | None = None,
) -> list[str]:
    errors: list[str] = []
    if oidc_private_keys is not None:
        pems = [str(k.get("pem", "")).strip() for k in oidc_private_keys]
        if not pems:
            errors.append("OIDC_PRIVATE_KEYS must hold the sign-in provider's key (slice 026g).")
        elif oidc_test_key_pem and oidc_test_key_pem.strip() in pems:
            errors.append(
                "OIDC_PRIVATE_KEYS must be set to a real key; the TEST-ONLY key is refused "
                "(manage.py oidc_key new)."
            )
    if oidc_test_site:
        errors.append("OIDC_TEST_SITE must be off in production (it is a test page).")
    if email_host is not None and _is_test_mail_host(email_host):
        errors.append(
            f"EMAIL_URL must point to a real SMTP service in production (host {email_host})."
        )
    if (
        default_from_email is not None
        and site_url is not None
        and not _sender_on_site_domain(default_from_email, site_url)
    ):
        errors.append(
            "DEFAULT_FROM_EMAIL must be an address on the site's own domain "
            "(receivers reject mail whose sender domain isn't authenticated)."
        )
    if csrf_trusted_origins is not None and not csrf_trusted_origins:
        errors.append("CSRF_TRUSTED_ORIGINS must list https://<domain> in production.")
    for name, url in (("CACHE_URL", cache_url), ("CELERY_BROKER_URL", celery_broker_url)):
        if url is not None and not _redis_has_password(url):
            errors.append(f"{name} must include the Redis password (redis://:<password>@redis…).")
    if session_cookie_secure is False:
        errors.append("SESSION_COOKIE_SECURE must be True in production.")
    if csrf_cookie_secure is False:
        errors.append("CSRF_COOKIE_SECURE must be True in production.")
    return errors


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
    email_host: str | None = None,
    default_from_email: str | None = None,
    site_url: str | None = None,
    csrf_trusted_origins: list[str] | None = None,
    tusd_hook_secret: str | None = None,
    cache_url: str | None = None,
    celery_broker_url: str | None = None,
    session_cookie_secure: bool | None = None,
    csrf_cookie_secure: bool | None = None,
    oidc_private_keys: list[dict] | None = None,
    oidc_test_key_pem: str | None = None,
    oidc_test_site: bool | None = None,
) -> list[str]:
    """Errors that must stop a production(-like) server from starting.

    `allow_test_features` is True only in config/settings/ci.py (the CI stack): it permits the
    dummy social provider, a mail catcher, plain http and a password-less Redis, never weak
    secrets, a wildcard host or DEBUG. The slice 014 values default to None (not checked) so
    callers that don't have them stay valid; prod.py and the system check pass all of them.
    """
    errors: list[str] = []
    if "*" in allowed_hosts:
        errors.append("ALLOWED_HOSTS must name the real hosts, never '*' (DJANGO_ALLOWED_HOSTS).")
    if tusd_hook_secret is not None and len(tusd_hook_secret) < MIN_REVALIDATE_SECRET_LENGTH:
        errors.append(
            "TUSD_HOOK_SECRET must be a random value of at least "
            f"{MIN_REVALIDATE_SECRET_LENGTH} characters (it authenticates upload hooks)."
        )
    if not allow_test_features:
        errors += _production_only_errors(
            email_host=email_host,
            default_from_email=default_from_email,
            site_url=site_url,
            csrf_trusted_origins=csrf_trusted_origins,
            cache_url=cache_url,
            celery_broker_url=celery_broker_url,
            session_cookie_secure=session_cookie_secure,
            csrf_cookie_secure=csrf_cookie_secure,
            oidc_private_keys=oidc_private_keys,
            oidc_test_key_pem=oidc_test_key_pem,
            oidc_test_site=oidc_test_site,
        )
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
