#!/usr/bin/env python3
"""Load check for slice 005 SC-006: N viewers report progress every 15 s while pages are sampled.

Against the production image (`just e2e-ci` stack), never a real site. Standard library only. Viewers
share one signed-in session cookie (from --cookie) unless the server throttles them: the throttle is
per user, so pass several cookies with --cookie-file, one per line, for a true 200-viewer run.

    python scripts/progress-load.py --base http://127.0.0.1:8090 --cookie-file cookies.txt \
        --lesson <lesson-key> --viewers 200 --minutes 5
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import threading
import time
import urllib.error
import urllib.request

INTERVAL = 15.0
PAGES = ["/", "/courses", "/courses/algebra-basics"]


def request(url: str, method: str = "GET", body: dict | None = None, cookie: str = "") -> int:
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"} if data else {}
    if cookie:
        token = next(
            (p.split("=", 1)[1] for p in cookie.split("; ") if p.startswith("csrftoken=")), ""
        )
        headers |= {"Cookie": cookie, "X-CSRFToken": token, "Referer": url}
    call = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(call, timeout=30) as response:
            response.read()
            return response.status
    except urllib.error.HTTPError as error:
        return error.code
    except OSError:
        return 0


def viewer(
    args: argparse.Namespace, cookie: str, stop: float, out: list[tuple[int, float]]
) -> None:
    time.sleep(random.uniform(0, INTERVAL))  # spread out, as real viewers are
    url = f"{args.base}/api/v1/me/progress/lessons/{args.lesson}/"
    position = random.randint(0, 200)
    while time.time() < stop:
        started = time.perf_counter()
        status = request(url, "PUT", {"position": position, "percent": 1}, cookie)
        out.append((status, time.perf_counter() - started))
        position += 15
        time.sleep(INTERVAL)


def sampler(args: argparse.Namespace, stop: float, out: dict[str, list[float]]) -> None:
    while time.time() < stop:
        for path in PAGES:
            started = time.perf_counter()
            request(f"{args.base}{path}")
            out.setdefault(path, []).append(time.perf_counter() - started)
        time.sleep(2)


def percentile(values: list[float], share: float) -> float:
    if len(values) < 2:
        return values[0] if values else 0.0
    return statistics.quantiles(values, n=100)[int(share) - 1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8090")
    parser.add_argument("--lesson", required=True, help="A public lesson's key")
    parser.add_argument("--cookie", default="", help="Session and CSRF cookies of a signed-in user")
    parser.add_argument("--cookie-file", help="One cookie string per line")
    parser.add_argument("--viewers", type=int, default=200)
    parser.add_argument("--minutes", type=float, default=5)
    args = parser.parse_args()

    cookies = [args.cookie] if args.cookie else []
    if args.cookie_file:
        with open(args.cookie_file, encoding="utf-8") as handle:
            cookies = [line.strip() for line in handle if line.strip()]
    if not cookies:
        parser.error("--cookie or --cookie-file is required")

    idle: dict[str, list[float]] = {}
    sampler(args, time.time() + 20, idle)

    stop = time.time() + args.minutes * 60
    reports: list[tuple[int, float]] = []
    pages: dict[str, list[float]] = {}
    threads = [
        threading.Thread(
            target=viewer, args=(args, cookies[i % len(cookies)], stop, reports), daemon=True
        )
        for i in range(args.viewers)
    ]
    threads.append(threading.Thread(target=sampler, args=(args, stop, pages), daemon=True))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=args.minutes * 60 + 60)

    statuses: dict[int, int] = {}
    for status, _ in reports:
        statuses[status] = statuses.get(status, 0) + 1
    latencies = [seconds for status, seconds in reports if status == 200]
    print(f"viewers: {args.viewers}, users: {len(cookies)}, reports: {len(reports)}")
    print(f"rate: {len(reports) / (args.minutes * 60):.1f}/s, statuses: {statuses}")
    if latencies:
        print(
            f"report p50 {percentile(latencies, 50) * 1000:.0f} ms, "
            f"p95 {percentile(latencies, 95) * 1000:.0f} ms"
        )
    for path in PAGES:
        before, during = idle.get(path, []), pages.get(path, [])
        print(
            f"{path}: idle p95 {percentile(before, 95) * 1000:.0f} ms, "
            f"under load p95 {percentile(during, 95) * 1000:.0f} ms"
        )


if __name__ == "__main__":
    main()
