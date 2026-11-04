"""Originals are never public (constitution VI, FR-009, research R3/R5).

Structural checks: the originals volume is mounted only where processing runs (never in Caddy), no
URL pattern serves it, and Caddy serves streams with the agreed cache rules.
"""

from pathlib import Path

import pytest
import yaml
from django.urls import get_resolver

REPO = Path(__file__).resolve().parents[4]
COMPOSE = [REPO / "infra/docker/compose.dev.yml", REPO / "infra/docker/compose.ci.yml"]
CADDYFILE = REPO / "infra/docker/caddy/Caddyfile.dev"


def mounts(service: dict) -> str:
    return " ".join(str(v) for v in service.get("volumes", []))


@pytest.mark.parametrize("compose_file", COMPOSE, ids=lambda p: p.name)
def test_caddy_never_mounts_originals(compose_file):
    services = yaml.safe_load(compose_file.read_text(encoding="utf-8"))["services"]
    assert "video_originals" not in mounts(services["caddy"])
    assert "video_originals" in mounts(services["worker-video"]) or "<<" in services["worker-video"]


def test_no_url_pattern_mentions_originals():
    def walk(patterns, prefix=""):
        for pattern in patterns:
            route = prefix + str(pattern.pattern)
            if hasattr(pattern, "url_patterns"):
                yield from walk(pattern.url_patterns, route)
            else:
                yield route

    assert not [r for r in walk(get_resolver().url_patterns) if "original" in r.lower()]


def test_caddy_stream_rules():
    caddy = CADDYFILE.read_text(encoding="utf-8")
    assert 'Cache-Control "public, max-age=31536000, immutable"' in caddy
    assert "application/vnd.apple.mpegurl" in caddy and "video/iso.segment" in caddy
    assert "/srv/video-originals" not in caddy and "browse" not in caddy
