"""Nothing in this slice changes the public website or its API (FR-028, SC-008)."""

from __future__ import annotations

from pathlib import Path

from django.conf import settings
from django.urls import get_resolver

API = Path(settings.BASE_DIR)


def _routes(resolver, prefix=""):
    for pattern in resolver.url_patterns:
        route = prefix + str(pattern.pattern)
        if hasattr(pattern, "url_patterns"):
            yield from _routes(pattern, route)
        else:
            yield route, getattr(pattern, "name", None) or ""


def test_every_workspace_url_lives_under_the_staff_admin():
    names = {"course_analytics", "course_funnel", "learners", "learner", "audit"}
    found = [route for route, name in _routes(get_resolver()) if name in names]
    ours = [route for route in found if "reports/" in route]
    assert len(ours) >= len(names)
    assert all(route.startswith("cms-admin/") for route in ours), ours


def test_the_workspace_adds_no_api_and_no_public_template():
    app = API / "workspace"
    assert not (app / "api.py").exists()
    assert not (app / "urls.py").exists()
    assert not (app / "serializers.py").exists()
    templates = [path.relative_to(app / "templates").as_posix() for path in app.rglob("*.html")]
    assert templates and all(
        name.startswith(("wagtailadmin/", "workspace/")) for name in templates
    ), templates


def test_the_public_api_schema_does_not_mention_the_workspace():
    schema = (API.parent.parent / "packages/api-client/schema.yml").read_text(encoding="utf-8")
    assert "workspace" not in schema.lower()
    assert "learner_viewed" not in schema and "report_exported" not in schema
