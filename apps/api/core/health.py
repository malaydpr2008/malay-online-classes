"""Readiness checks for the shared database, cache and worker (contracts/health.openapi.yaml)."""

from __future__ import annotations

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass
from typing import Literal

from django.core.cache import cache
from django.db import connection

CheckStatus = Literal["ok", "fail"]
OverallStatus = Literal["ok", "degraded", "down"]

PROBE_KEY = "health:probe"
DEFAULT_TIMEOUT = 1.5  # seconds per check; checks run concurrently, so the total stays < 2 s


@dataclass(frozen=True)
class CheckResult:
    status: CheckStatus
    latency_ms: int
    detail: str | None = None


def _elapsed_ms(started: float) -> int:
    return max(0, round((time.monotonic() - started) * 1000))


def _timed(fn: Callable[[], None]) -> CheckResult:
    started = time.monotonic()
    try:
        fn()
    except Exception as exc:  # any failure means the dependency is unhealthy
        return CheckResult("fail", _elapsed_ms(started), f"{type(exc).__name__}: {exc}"[:300])
    return CheckResult("ok", _elapsed_ms(started))


def check_database() -> CheckResult:
    def probe() -> None:
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        finally:
            connection.close()  # runs in a worker thread; never leak its connection

    return _timed(probe)


def check_cache() -> CheckResult:
    def probe() -> None:
        token = str(time.time_ns())
        cache.set(PROBE_KEY, token, timeout=10)
        if cache.get(PROBE_KEY) != token:
            raise RuntimeError("cache round-trip mismatch")

    return _timed(probe)


def check_worker() -> CheckResult:
    def probe() -> None:
        from config.celery import app

        # limit=1: return as soon as one worker answers instead of waiting the full timeout
        if not app.control.ping(timeout=1.0, limit=1):
            raise RuntimeError("no worker replied to ping")

    return _timed(probe)


def run_checks(timeout: float = DEFAULT_TIMEOUT) -> dict[str, CheckResult]:
    """Run all checks concurrently; a check that exceeds `timeout` counts as failed."""
    checks: dict[str, Callable[[], CheckResult]] = {
        "database": check_database,
        "cache": check_cache,
        "worker": check_worker,
    }
    pool = ThreadPoolExecutor(max_workers=len(checks), thread_name_prefix="health")
    futures = {name: pool.submit(fn) for name, fn in checks.items()}
    deadline = time.monotonic() + timeout
    results: dict[str, CheckResult] = {}
    for name, future in futures.items():
        try:
            results[name] = future.result(timeout=max(0.0, deadline - time.monotonic()))
        except FutureTimeout:
            results[name] = CheckResult(
                "fail", round(timeout * 1000), f"timed out after {timeout}s"
            )
    pool.shutdown(wait=False, cancel_futures=True)
    return results


def aggregate(results: dict[str, CheckResult]) -> OverallStatus:
    if results["database"].status == "fail":
        return "down"
    if any(r.status == "fail" for r in results.values()):
        return "degraded"
    return "ok"
