"""Slice 026g: the oidc_site and oidc_key commands (T010, T011); prod refuses test keys (T003)."""

from __future__ import annotations

import base64
import io
import json
from typing import Any

import pytest
from allauth.idp.oidc.models import Client as Site
from django.conf import settings
from django.core.management import CommandError, call_command
from django.test import override_settings

from config.settings.guards import production_settings_errors

pytestmark = pytest.mark.django_db
URL = "https://community.malayonlineclasses.in/api/v1/auth/oidc/callback/"
SECRET = "c" * 40


def run(*args: str, stdin: str = "") -> str:
    out = io.StringIO()
    import sys

    old = sys.stdin
    sys.stdin = io.StringIO(stdin)
    try:
        call_command("oidc_site", *args, stdout=out)
    finally:
        sys.stdin = old
    return out.getvalue()


def add(*extra: str, stdin: str = SECRET + "\n") -> str:
    return run(
        "add",
        "community",
        "--name",
        "Community",
        "--redirect",
        URL,
        "--logout",
        "https://community.malayonlineclasses.in/",
        "--secret-stdin",
        *extra,
        stdin=stdin,
    )


def test_add_is_idempotent_and_keeps_the_secret_hashed():
    assert "added: community" in add()
    assert "updated: community" in add()
    site = Site.objects.get(id="community")
    assert Site.objects.count() == 1
    assert site.secret != SECRET and site.check_secret(SECRET)
    assert site.skip_consent is True
    assert site.get_redirect_uris() == [URL]
    assert sorted(site.get_scopes()) == ["email", "openid", "profile"]
    assert sorted(site.get_grant_types()) == ["authorization_code", "refresh_token"]


def test_outside_sites_ask_for_consent():
    add("--outside")
    assert Site.objects.get(id="community").skip_consent is False


def test_a_generated_secret_is_printed_once_and_show_never_prints_it():
    out = run("add", "studio", "--name", "Studio", "--redirect", "https://studio.example/cb/")
    secret = out.split("secret (shown once): ")[1].strip()
    assert Site.objects.get(id="studio").check_secret(secret)
    shown = run("show", "studio")
    assert secret not in shown and "https://studio.example/cb/" in shown


@pytest.mark.parametrize(
    "bad",
    ["https://*.example/cb/", "https://x.example/cb/?a=1", "/relative/", "ftp://x.example/"],
)
def test_wildcards_queries_and_odd_addresses_are_refused(bad: str):
    with pytest.raises(CommandError):
        run("add", "x1", "--name", "X", "--redirect", bad)


@override_settings(MOC_ENFORCE_PROD_CHECKS=True)
def test_production_needs_https():
    with pytest.raises(CommandError):
        run("add", "x1", "--name", "X", "--redirect", "http://x.example/cb/")


def test_short_secrets_and_bad_ids_are_refused():
    with pytest.raises(CommandError):
        add(stdin="short\n")
    with pytest.raises(CommandError):
        run("add", "Not An Id", "--name", "X", "--redirect", URL)


def test_set_secret_and_remove():
    add()
    run("set-secret", "community", "--secret-stdin", stdin="d" * 40 + "\n")
    assert Site.objects.get(id="community").check_secret("d" * 40)
    assert "community" in run("list")
    run("remove", "community")
    assert not Site.objects.exists()


def test_oidc_key_prints_a_usable_value():
    out = io.StringIO()
    call_command("oidc_key", "new", stdout=out)
    keys = json.loads(base64.b64decode(out.getvalue().strip()))
    assert len(keys) == 1
    assert keys[0]["pem"].startswith("-----BEGIN PRIVATE KEY-----")
    assert keys[0]["issued_at"].endswith("Z")


def _guard(**oidc):
    good: dict[str, Any] = {
        "debug": False,
        "secret_key": "k" * 64,
        "allowed_hosts": ["malayonlineclasses.example"],
        "mfa_encryption_key": "dGVzdC1vbmx5LWtleS1ub3Qtc2VjcmV0LTAxMjM0NTY=",
        "dummy_social": False,
        "email_backend": "django.core.mail.backends.smtp.EmailBackend",
        "cms_revalidate_secret": "r" * 40,
    }
    return production_settings_errors(**good, **oidc)


def test_production_refuses_the_test_key_and_the_test_site():
    test_pem = settings.OIDC_TEST_KEY_FILE.read_text()
    errors = _guard(oidc_private_keys=[{"pem": test_pem}], oidc_test_key_pem=test_pem)
    assert any("TEST-ONLY" in e for e in errors)
    assert any("OIDC_PRIVATE_KEYS" in e for e in _guard(oidc_private_keys=[]))
    assert any("OIDC_TEST_SITE" in e for e in _guard(oidc_test_site=True))
    assert _guard(oidc_private_keys=[{"pem": "real"}], oidc_test_key_pem=test_pem) == []


def test_ci_may_use_the_test_key():
    test_pem = settings.OIDC_TEST_KEY_FILE.read_text()
    errors = _guard(
        oidc_private_keys=[{"pem": test_pem}],
        oidc_test_key_pem=test_pem,
        oidc_test_site=True,
        allow_test_features=True,
    )
    assert errors == []
