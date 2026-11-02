"""Contract tests for specs/000-foundation/contracts/health.openapi.yaml."""

from datetime import datetime
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APIClient

from core import health

READINESS = "/api/v1/health/"
LIVENESS = "/api/v1/health/live/"

OK = health.CheckResult(status="ok", latency_ms=3)
FAIL = health.CheckResult(status="fail", latency_ms=1000, detail="connection refused")


def _patch_checks(database=OK, cache=OK, worker=OK):
    return patch.multiple(
        health,
        check_database=lambda: database,
        check_cache=lambda: cache,
        check_worker=lambda: worker,
    )


def _assert_service_status_shape(body):
    assert set(body) == {"status", "version", "time", "checks"}
    assert body["status"] in {"ok", "degraded", "down"}
    assert isinstance(body["version"], str) and body["version"]
    datetime.fromisoformat(body["time"])  # ISO-8601
    assert set(body["checks"]) == {"database", "cache", "worker"}
    for result in body["checks"].values():
        assert result["status"] in {"ok", "fail"}
        assert isinstance(result["latency_ms"], int) and result["latency_ms"] >= 0


@pytest.fixture
def client():
    return APIClient()


def test_readiness_ok_returns_200(client):
    with _patch_checks():
        response = client.get(READINESS)
    assert response.status_code == 200
    body = response.json()
    _assert_service_status_shape(body)
    assert body["status"] == "ok"
    assert all(c["status"] == "ok" for c in body["checks"].values())


@override_settings(APP_VERSION="v-test-123")
def test_readiness_reports_app_version(client):
    with _patch_checks():
        assert client.get(READINESS).json()["version"] == "v-test-123"


def test_database_failure_is_down_503(client):
    with _patch_checks(database=FAIL):
        response = client.get(READINESS)
    assert response.status_code == 503
    body = response.json()
    _assert_service_status_shape(body)
    assert body["status"] == "down"
    assert body["checks"]["database"]["status"] == "fail"


@pytest.mark.parametrize("failing", ["cache", "worker"])
def test_cache_or_worker_failure_is_degraded_503(client, failing):
    with _patch_checks(**{failing: FAIL}):
        response = client.get(READINESS)
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["checks"][failing]["status"] == "fail"
    assert body["checks"]["database"]["status"] == "ok"


def test_detail_hidden_from_anonymous_when_not_debug(client):
    with _patch_checks(cache=FAIL):
        body = client.get(READINESS).json()
    assert "detail" not in body["checks"]["cache"]


@override_settings(DEBUG=True)
def test_detail_shown_in_debug(client):
    with _patch_checks(cache=FAIL):
        body = client.get(READINESS).json()
    assert body["checks"]["cache"]["detail"] == "connection refused"


@pytest.mark.django_db
def test_detail_shown_to_staff(client):
    staff = get_user_model().objects.create_user(
        email="staff@x.com", password="pw-123456789", is_staff=True
    )
    client.force_authenticate(staff)
    with _patch_checks(cache=FAIL):
        body = client.get(READINESS).json()
    assert body["checks"]["cache"]["detail"] == "connection refused"


def test_ok_checks_have_no_detail(client):
    with _patch_checks():
        body = client.get(READINESS).json()
    assert all("detail" not in c for c in body["checks"].values())


def test_liveness_always_ok_even_when_dependencies_fail(client):
    with _patch_checks(database=FAIL, cache=FAIL, worker=FAIL):
        response = client.get(LIVENESS)
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_endpoints_are_public_get_only(client):
    with _patch_checks():
        assert client.post(READINESS).status_code == 405
        assert client.post(LIVENESS).status_code == 405


def test_aggregate_rules():
    assert health.aggregate({"database": OK, "cache": OK, "worker": OK}) == "ok"
    assert health.aggregate({"database": FAIL, "cache": OK, "worker": OK}) == "down"
    assert health.aggregate({"database": FAIL, "cache": FAIL, "worker": FAIL}) == "down"
    assert health.aggregate({"database": OK, "cache": FAIL, "worker": OK}) == "degraded"
    assert health.aggregate({"database": OK, "cache": OK, "worker": FAIL}) == "degraded"


def test_run_checks_times_out_slow_check():
    import time

    def slow():
        time.sleep(5)
        return OK

    started = time.monotonic()
    with patch.multiple(
        health, check_database=slow, check_cache=lambda: OK, check_worker=lambda: OK
    ):
        results = health.run_checks(timeout=0.5)
    assert time.monotonic() - started < 2
    assert results["database"].status == "fail"
    assert "timed out" in (results["database"].detail or "")
