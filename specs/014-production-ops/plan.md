# Implementation Plan: Production Ops, App Side (Slice 014)

**Branch**: `014-production-ops` | **Date**: 2026-11-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/014-production-ops/spec.md`

## Summary

Deliver everything the server agent needs to run the site from a tested commit, and nothing it owns. That covers
home-cloud requests R5 and R7 plus the gaps found:
- the deploy-gate command `just gate`, which runs in one pinned container
- `compose.prod.yml` and `.env.prod.example`
- one production Caddyfile, also used by the CI stack, with documents-only security headers, an enforced CSP, the
  refused paths and a bilingual maintenance page
- the recipes `build-prod`, `up-prod`, `migrate-prod` and `rollback`
- a read-only `restore_check` command
- a production-safe `setup_site` command
- Brevo SMTP through the existing `EMAIL_URL`, with a stricter production guard
- runbooks, and a coordination update in home-cloud

Part A is proven here. Locally that means `just prod-smoke` and `just gate` in a clean Linux container. In CI the whole
E2E suite runs behind the production router and fails on any CSP violation. Part B (tunnel, restore drill, alert) is
run by the server agent. Design decisions are in [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 (Django 5.2), TypeScript 5 / Node 24 (Next.js 16), POSIX shell, Caddyfile

**Primary Dependencies**: Docker Compose v2, Caddy 2, cloudflared (pinned), Redis 7, gunicorn (gthread), Celery,
django-environ (`EMAIL_URL`), Playwright (pinned image for the gate). **No new Python or web dependency.**

**Storage**: Host PostgreSQL 17 via `DATABASE_URL` (prod); throwaway pgvector PostgreSQL 17 in tests. Host HDD folders
for media, video originals and uploads. No model or migration change.

**Testing**: pytest (guards, `setup_site`, `restore_check`, `migration_state`, seed guards), Vitest (maintenance page
languages, gate parity script), Playwright (router headers, refused paths, CSP fixture on every test),
`just prod-smoke` (production stack with throwaway values), `just gate` (clean Ubuntu 24.04 container/VM).

**Target Platform**: Ubuntu 26.04 host → Incus apps VM → Docker Compose (prod); Ubuntu 24.04 throwaway VM (gate).

**Project Type**: Web application (Next.js + Django API) plus operations files.

**Performance Goals**: Budgets unchanged and still met behind the production router: home JS ≤ 150 KB (header bytes
count), CLS ≤ 0.1, LCP ≤ 2.0 s. Stack healthy ≤ 5 min after start; rollback healthy ≤ 2 min.

**Constraints**: First PC untrusted (D16/D17): no production secrets, images or SSH. Gate needs only Docker, git and
`just`, uses no secrets, and reaches the network only for packages and images. No self-hosted video through the tunnel.
32 GB RAM shared with PostgreSQL.

**Scale/Scope**: One host; services as in the Contract; launch traffic in the hundreds of concurrent viewers
(measured: 200 viewers fine in slice 005).

## Constitution Check

*Gate: must pass before Phase 0 research; re-checked after Phase 1 design.*

| Principle | How this slice complies |
|---|---|
| I. API-first, one backend | No API change. Business rules stay in Django: guards, `setup_site`, `restore_check`, `migration_state` |
| II. Vertical slices via Spec Kit | specify → clarify → plan → tasks → analyze; Part A / Part B split recorded in the spec |
| III. Test-first where it matters | Guards, restore check, rollback check and seed guards get pytest first. The router gets E2E. The stack gets a smoke script with planted faults (SC-001, SC-002, SC-007) |
| IV. Bilingual and structured | The maintenance page is en + hi (static, documented exception to next-intl, unit-tested). Emails are already bilingual |
| V. Premium, accessible, fast | Headers stay off `/_next/static`, so the JS budget is unchanged. The maintenance page uses brand tokens, light/dark, AA contrast and no JS. Lighthouse now measures behind the production router |
| VI. Secure and private by default | Enforced CSP, HSTS, private paths 404, Redis password, non-root containers (2 documented exceptions), secrets only in the server's `.env` (mode 600), read-only restore check that prints no personal data |
| VII. Self-hosted, reproducible ops | Compose prod file, pinned images and tools, gate in a pinned container, restore-tested backups (check supplied), tunnel only. No new service: GlitchTip declined |
| VIII. Simplicity | Reuses compose.ci images, `EMAIL_URL` and existing health checks. One Caddyfile with a two-file video switch. No orchestration layer |
| IX. Automate repetition | `just gate`, `prod-smoke`, `build-prod`, `up-prod`, `migrate-prod`, `rollback`, `restore-check`, `setup-site`, plus the parity check |

**Result: PASS** (pre- and post-design). One item in Complexity Tracking.

## Project Structure

### Documentation

```text
specs/014-production-ops/
├── spec.md
├── plan.md               # this file
├── research.md           # R1–R15
├── data-model.md         # no schema change; the report and variable shapes
├── quickstart.md         # Part A validation, Part B handover
├── contracts/
│   ├── env-prod.md       # every production variable
│   ├── recipes.md        # just recipes: inputs, outputs, exit codes
│   ├── router.md         # paths, headers, CSP, maintenance page
│   └── restore-check.md  # command, output, exit codes
├── checklists/requirements.md
├── tasks.md              # /speckit-tasks
└── validation.md         # at wrap-up
```

### Source Code

```text
infra/docker/
├── compose.prod.yml              # NEW: production stack (R8)
├── compose.prod-test.yml         # NEW: throwaway Postgres for prod-smoke (R14)
├── compose.gate.yml              # NEW: publishes CI Postgres/Redis on 127.0.0.1 for the gate (R1)
├── compose.ci.yml                # CHANGED: caddy uses Caddyfile.prod + MOC_SELF_HOSTED_VIDEO=serve (R5)
├── .env.prod.example             # NEW: variables template (contracts/env-prod.md)
├── gate/Dockerfile               # NEW: pinned gate image (R1)
└── caddy/
    ├── Caddyfile.dev             # unchanged (dev HMR)
    ├── Caddyfile.prod            # NEW: production router (R3–R5, R7)
    ├── video-refuse.caddy        # NEW
    ├── video-serve.caddy         # NEW
    └── maintenance/index.html    # NEW: bilingual 503 page (R7)

scripts/
├── gate/run.sh, gate/steps.sh    # NEW: gate runner and step list (R1, R2)
├── check-gate-parity.mjs         # NEW (R2)
└── prod/smoke.sh, prod/tag.sh, prod/guard-host.sh   # NEW (R8, R13, R14)

apps/api/
├── config/settings/guards.py     # CHANGED: mail host, sender domain, Redis password, no '*' host (FR-011, FR-019)
├── config/settings/prod.py       # CHANGED: pass new values; CSRF_TRUSTED_ORIGINS from env
├── config/gunicorn.py            # CHANGED: workers/timeouts/max_requests from env (R8)
├── core/management/commands/
│   ├── setup_site.py             # NEW (R10)
│   ├── restore_check.py          # NEW (R12)
│   └── migration_state.py        # NEW (R11)
├── core/restore.py               # NEW: comparison logic (pure, testable)
└── */management/commands/seed_*.py  # CHANGED: refuse production (R10)

apps/web/
├── e2e/fixtures (base)           # CHANGED: fail on CSP violation (R6)
├── e2e/security-router.spec.ts   # NEW (R6)
└── tests/unit/maintenance-page.test.ts, gate-parity.test.ts   # NEW

justfile                          # NEW recipes: gate, prod-smoke, build-prod, up-prod, migrate-prod, rollback,
                                  #   restore-check, setup-site; verify --fast runs the parity check
.github/workflows/ci.yml          # CHANGED: contract job runs the parity check and `caddy validate`
docs/09-ops.md                    # CHANGED: matches the Contract; Redis policy; email; gate
docs/runbooks/production-deploy.md, production-email.md   # NEW
docs/runbooks/social-login-setup.md                       # CHANGED: production callback URLs
```

**Structure Decision**: Existing web-application layout. Ops files go in `infra/docker/` and `scripts/`, and Django
commands in `core` (the cross-cutting app). Nothing new goes in the web bundle.

## Performance budgets

- **Home JS ≤ 150 KB:** no client code changes. Security headers are **not** sent on `/_next/static/*` (R3), because
  Lighthouse's transfer size includes header bytes (about 37 B of headroom today). Only the documents carry the CSP.
  CI Lighthouse now runs behind `Caddyfile.prod`, so it measures the production router. Expected document change:
  +~1.1 KB of headers on the HTML response, which is not counted as JS.
- **LCP/CLS:** no rendering change. The maintenance page is outside the measured routes. `just lcp-compare main` at
  wrap-up, and CI decides.
- **Stack start ≤ 5 min / rollback ≤ 2 min:** measured by `prod-smoke` (start) and a rollback in `prod-smoke --rollback`.

## en/hi strings

No next-intl strings. The only new user-facing text is the maintenance page (static HTML, both languages in one file):

| Key | en | hi |
|---|---|---|
| title | We'll be back shortly | हम जल्द ही वापस आएँगे |
| body | The site is being updated or is briefly unavailable. Please try again in a minute. | साइट अपडेट हो रही है या कुछ समय के लिए उपलब्ध नहीं है। कृपया एक मिनट बाद फिर कोशिश करें। |
| action | Try again | फिर कोशिश करें |

`maintenance-page.test.ts` checks that both blocks exist with `lang="en"` and `lang="hi"`, that there is no `<script>`,
and that the colours meet AA contrast in light and dark.

## API endpoints

None. OpenAPI and `packages/api-client` are unchanged. The `contract` CI job proves it.

## Tests that prove each acceptance criterion

| Criterion | Test |
|---|---|
| SC-001 gate passes; 4 planted faults fail it | `just gate` on `main` in a clean Ubuntu 24.04 container (VM on the server, Part B); planted faults on a throwaway branch, results in `validation.md` |
| SC-002 stack healthy ≤ 5 min; 5 unsafe settings refused | `just prod-smoke`, `just prod-smoke --unsafe`; pytest `test_guards.py` (new cases) |
| SC-003 private paths 404, headers on every sampled response | `security-router.spec.ts` (CI stack, production Caddyfile); `prod-smoke` repeats it on the prod stack |
| SC-004 zero CSP violations | Every E2E test fails on a violation (fixture); suite covers all named pages, en + hi |
| SC-005 budgets | CI Lighthouse behind `Caddyfile.prod`; `just lcp-compare main` |
| SC-006 email arrives ≤ 60 s, not spam | Manual with Brevo test sender at wrap-up if the Owner's account exists; otherwise Part B (owed, recorded). pytest: guard rejects mailpit/localhost/.local hosts and off-domain senders |
| SC-007 restore check pass + 3 damages fail | pytest `test_restore_check.py` (two test databases: copy, delete rows, drop table, roll back a migration row) |
| SC-008 tunnel, drill, alert | Part B, server agent, logged in the coordination file |
| SC-009 rollback ≤ 2 min | `prod-smoke --rollback` (two local tags); pytest `test_migration_state.py` for the refusal |
| FR-004 no drift | `check-gate-parity.mjs` + `gate-parity.test.ts` (fixture workflow with a missing step fails) |
| FR-024 no demo content | pytest `test_setup_site.py`: pages exist, zero courses/questions/users/likes/reports, no UPI ID; each demo seed refuses under prod checks |

## Complexity Tracking

| Addition | Why needed | Simpler alternative rejected because |
|---|---|---|
| Gate container image (`infra/docker/gate/Dockerfile`) | The VM has only Docker, git and `just`. Tests need Python, Node, browsers, ffmpeg and libraqm at pinned versions | Installing tools on the VM host needs root apt installs and drifts with Ubuntu updates |

## Production impact (home-cloud coordination)

Updated in this session in `malaydpr2008/home-cloud` `docs/07-coordination.md`, by PR, only our rows and the Log:
- Log: owner 2026-11-10, deployment first; slice 014 started; R5 and R7 in progress with the planned paths.
- New requests:
  - email row change to Brevo SMTP, with the Brevo account and sender-domain DNS needed (Owner + Server)
  - buy the domain (O8, Owner)
  - Google, Facebook and YouTube keys and production callback URLs in the VM's `.env` (Owner + Server)
  - the gate VM's minimum size, about 4 vCPU, 12 GB RAM and 40 GB disk (*unverified* until measured; for R8)
- R9 stays open (ctype question).

When Part A merges, the Log records the delivered file paths, and R5 and R7 move to Done after Part B.

## CI cost

- **Contract job:** +parity check and `caddy validate` (a few seconds).
- **E2E:** same tests; the CSP fixture adds no run time. Caddy config changes.
- **Gate:** not run in GitHub CI (it is the server's). Run locally once at wrap-up.
