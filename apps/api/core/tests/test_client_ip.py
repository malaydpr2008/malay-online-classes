"""Slice 014: rate limits key on the visitor, not on the router.

Every deployment has exactly one trusted proxy in front of Django: Caddy, which sets
X-Forwarded-For to a single value (the visitor's IP; behind the tunnel it comes from
Cloudflare's CF-Connecting-IP). Without this, allauth and DRF would see Caddy's container
address and every visitor would share one bucket.
"""

from allauth.core.internal.httpkit import get_client_ip
from django.conf import settings
from django.test import RequestFactory
from rest_framework.request import Request
from rest_framework.throttling import BaseThrottle


def test_one_trusted_proxy_is_configured():
    assert settings.ALLAUTH_TRUSTED_PROXY_COUNT == 1
    assert settings.REST_FRAMEWORK["NUM_PROXIES"] == 1


def test_allauth_uses_the_ip_caddy_forwards():
    request = RequestFactory().get(
        "/", REMOTE_ADDR="172.18.0.5", HTTP_X_FORWARDED_FOR="203.0.113.7"
    )
    assert get_client_ip(request) == "203.0.113.7"


def test_a_spoofed_header_from_the_visitor_is_not_trusted():
    # Caddy replaces any X-Forwarded-For the visitor sends; if one ever got through, only the
    # last entry (the one Caddy added) counts.
    request = RequestFactory().get(
        "/", REMOTE_ADDR="172.18.0.5", HTTP_X_FORWARDED_FOR="1.1.1.1, 203.0.113.7"
    )
    assert get_client_ip(request) == "203.0.113.7"
    assert BaseThrottle().get_ident(Request(request)) == "203.0.113.7"


def test_without_a_proxy_the_socket_address_is_used():
    request = RequestFactory().get("/", REMOTE_ADDR="198.51.100.9")
    assert get_client_ip(request) == "198.51.100.9"
    assert BaseThrottle().get_ident(Request(request)) == "198.51.100.9"
