# Validation Record: Production Ops, App Side (Slice 014)

Part A (this repo) is validated here. Part B (tunnel, restore drill, outage alert on the server) is the server agent's
and is logged in home-cloud `docs/07-coordination.md`; the slice stays "waiting for server" until then.

## Summary: success criteria (2026-11-10)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 gate passes on clean Linux; 4 planted faults fail and are named | pass; 4 named | WSL `moc-ci` (Ubuntu, Docker only, no hub), committed HEAD from a git bundle: see § Gate. Clean run **PASS** (`53aae2f`, 34 min 54 s). Planted run (failing test, unused import, model change without migration, edited client): **api-tests, api-lint, api-migrations, client-fresh all FAIL and are named**, every other check still runs | ✅ |
| SC-002 stack healthy ≤ 5 min; 5 unsafe settings refused | ≤ 300 s; 5 of 5 | `just prod-smoke`: **52 s** to healthy (images built). `--unsafe`: **6 of 6 refused** (DEBUG on, Mailpit host, dummy social provider, short secret, Redis without password, missing media folder) | ✅ |
| SC-003 private paths 404, header set on every sampled response | 100 % | `security-router.spec.ts` (CI stack) and `prod-smoke`: 404 for internal hooks, `/cms-revalidate`, original images, documents, **`/media/videos/` in production mode**; CSP, HSTS, nosniff, referrer, frame, permissions headers on documents, API, admin, cards; none on `/_next/static` | ✅ |
| SC-004 zero CSP violations, main pages, en + hi | 0 | Every E2E test fails on a violation in our documents. First full run: 13 failures from 2 causes (Gravatar avatars in the Wagtail admin; our own `/embed/video` frame not in `frame-src`) plus 2 tests that assumed the old router. Fixed; the 10 affected specs re-run: **105 passed, 0 failed** | ✅ |
| SC-005 budgets | CI | see § Performance | ⏳ CI |
| SC-006 sign-up code in Gmail ≤ 60 s, not spam | | **Owed to Part B**: needs the Owner's Brevo account and the domain (home-cloud R10, R11). App side ready: guard, masked failure log, runbook | ⏳ Part B |
| SC-007 restore check passes on a good copy, fails on 3 damages | | `core/tests/test_restore_check.py` (9 tests): identical copy and small drift pass; missing rows (`short`), dropped table (`missing`), older migration state fail; migrations after `--backup-time` only warn; output has no personal data; unreachable target exits 2 without echoing the URL | ✅ |
| SC-008 tunnel, drill, alert | server | Part B | ⏳ Part B |
| SC-009 rollback healthy ≤ 2 min | ≤ 120 s | `prod-smoke --rollback`: refused while the database holds a newer migration; allowed once it matches; **19 s** to healthy. The rollback target was the same images re-tagged, so this times the mechanism, not a swap to older images | ✅ (mechanism) |

## Gate

| Run | Commit | Result |
|---|---|---|
| 1 | `f2cbc2f` | Setup error (exit 2): the Playwright image ships Node 26 without corepack. Fixed: Node 24.18.0 from nodejs.org, SHA-256 checked; pnpm via npm |
| 2 | `fd03748` | All checks pass (API tests 1,424 passed, 28 min) except e2e: port 8025 taken by this PC's dev stack (WSL distros share a network). Fixed: `GATE_HTTP_PORT` / `GATE_MAILPIT_PORT` (defaults 8080/8025 for the gate VM) |
| 3 | `14444cc` | All checks pass except e2e: 14 staff specs call `docker compose exec api manage.py …` and the toolbox had no Docker CLI. Fixed: Docker CLI + compose in the toolbox, the socket only for e2e, `E2E_COMPOSE_PROJECT` |
| 3f | `669def7` (planted faults) | api-lint, api-migrations, api-tests, client-fresh FAIL, named in the summary; exit 1 |
| 4 | `53aae2f` | **PASS, all 15 checks, 34 min 54 s** (API tests 21 min, E2E 11.6 min); exit 0 |

Toolbox first build about 4 minutes (Playwright image, Node, Python, Chrome); later runs reuse it. Total time per run
about 35 minutes on this PC, most of it API tests (21–28 min). Gate VM size (home-cloud R13) stays *unverified*
until the server measures it.

## Performance

`just lcp-compare main` on this PC (production builds, real throttling, median of 3; advisory, CI on Linux decides).
**Script bytes are identical to `main` on every route** (no client code changed; the CSP guard lives in E2E helpers).
LCP differences are run-to-run noise.

| Page | main LCP | this tree LCP | Scripts (both) |
|---|---|---|---|
| `/` | 974 ms | 1,022 ms | 155,994 B |
| `/hi` | 1,559 ms | 1,525 ms | 155,994 B |
| `/courses` | 1,240 ms | 1,249 ms | 155,994 B |
| `/hi/courses` | 1,616 ms | 1,450 ms | 155,994 B |
| `/courses/algebra-basics` | 1,115 ms | 1,004 ms | 162,894 B |
| `/courses/algebra-basics/what-is-a-variable` | 947 ms | 969 ms | 182,344 B |
| `/answers` | 1,087 ms | 1,065 ms | 155,994 B |
| `/answers/demo-q01` | 1,058 ms | 1,037 ms | 170,844 B |
| `/donate` | 835 ms | 858 ms | 155,994 B |
| `/search?q=algebra` (advisory) | 4,644 ms | 4,749 ms | 160,177 B |
| `/courses?q=python` (advisory) | 1,022 ms | 991 ms | 155,994 B |

`lcp-compare` serves Next directly, without the router. CI Lighthouse now runs behind `Caddyfile.prod`, where the
security headers go only on documents (not on the scripts that make up the JS budget); CI decides SC-005.

## Constitution re-check (after implementation)

| Principle | Result |
|---|---|
| I. API-first | No API change; rules in Django (guards, `setup_site`, `restore_check`, `migration_state`, client IP) |
| II. Vertical slices | Spec Kit flow on `014-production-ops`; a commit per story |
| III. Test-first | New pytest: guards (17 cases), client IP (4), setup/seed guards (10), migration state (3), email task (3), restore check (9). Vitest: gate parity (5), maintenance page (4). E2E: `security-router.spec.ts` plus the CSP guard on every spec. `prod-smoke` with planted faults |
| IV. Bilingual | Maintenance page en + hi (static, documented exception, unit-tested); no new next-intl strings |
| V. Fast, accessible | No client code changed; headers never on `/_next/static`; maintenance page AA in both themes, no JS |
| VI. Secure, private | Enforced CSP, HSTS, private paths 404, Redis password, non-root (2 documented exceptions), read-only restore check printing counts only, email failure logs masked, no Gravatar hashes of staff emails, rate limits keyed on the visitor |
| VII. Self-hosted | No new service (GlitchTip declined); memory limits ≈ 10 GB; everything pinned |
| VIII. Simplicity | One Caddyfile for production and CI; `EMAIL_URL` unchanged; one toolbox image (Complexity Tracking) |
| IX. Automate | `just gate`, `prod-smoke`, `build-prod`, `up-prod`, `migrate-prod`, `rollback`, `setup-site`, `restore-check`; parity check |

## Known issues and decisions

- **Rate limits were keyed on the router.** Behind Caddy, allauth and DRF saw the container's address, so every
  visitor shared one sign-up/login bucket (20 sign-ups an hour for the whole site). Caddy now sends one
  `X-Forwarded-For` (the visitor, from `CF-Connecting-IP` behind the tunnel) and Django trusts one proxy
  (`core/tests/test_client_ip.py`).
- **Gravatar is off** in the Wagtail admin (`WAGTAIL_GRAVATAR_PROVIDER_URL = None`): it sent hashes of staff emails to
  a third party and was the only off-site image the CSP blocked.
- **Email failures** no longer put the recipient in the worker log (SMTP errors quote it); permanent failures log a
  masked address after 5 retries.
- **A rare TOTP flake** in `accounts/tests/test_admin_2fa.py` (code made just before its 30 s window turned, under
  load from a parallel gate run) is fixed with `accounts/tests/totp.py::fresh_code`.
- The pre-commit hook now allows `.env.<name>.example` templates (real `.env` files are still blocked).
- The gate tests the **committed** HEAD only (it clones), by design. On this PC it runs in WSL `moc-ci` from a git
  bundle: that distro mounts no Windows drive and has no GitHub credentials.
- **Maintenance page coverage (FR-017):** CI and the gate check its content (`maintenance-page.test.ts`: both
  languages, no script, AA contrast) and the router config (`check-router.sh`); its live behaviour (503,
  `Retry-After`, shown while web is stopped) is proven by `just prod-smoke`, because an E2E run can't stop its own
  web service.
- **Redis runs as its image's `redis` user** (convergence T048): the `sh -c` start line bypassed the entrypoint's
  switch away from root. Checked: AOF written as `redis`.
- `prod-smoke` builds images tagged `prod-test` on this PC to test the files; they are never pushed or deployed (D16).
