# Tasks: Production Ops, App Side (Slice 014)

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md),
[contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Required (constitution III; plan § Tests). Write each story's tests first and see them fail.

Format: `- [ ] Txxx [P?] [USn?] description (path)`. Commit per story: `feat: … (014 USn)`.

## Phase 1: Setup

- [x] T001 Add `.gate/` and `.prod-smoke/` to `.gitignore`; create folders `infra/docker/gate/`, `infra/docker/caddy/maintenance/`, `scripts/gate/`, `scripts/prod/`
- [x] T002 [P] Add a `014 · Production ops` section stub to `docs/09-ops.md` linking the contracts in `specs/014-production-ops/contracts/` (filled in T060)

## Phase 2: Foundational (blocks US2, US4, US6)

- [x] T003 Write failing tests in `apps/api/config/tests/test_guards.py` for the new production refusals: mail host `mailpit`/`localhost`/`127.0.0.1`/`*.local`; `DEFAULT_FROM_EMAIL` domain not equal to (or a parent of) the `NEXT_PUBLIC_SITE_URL` host; `*` in `ALLOWED_HOSTS`; empty `CSRF_TRUSTED_ORIGINS`; `TUSD_HOOK_SECRET` shorter than 32; cache URL without a password. Also assert prod settings keep `SESSION_COOKIE_SECURE` and `CSRF_COOKIE_SECURE` on. Keep the `allow_test_features` path for the CI settings
- [x] T004 Extend `production_settings_errors()` in `apps/api/config/settings/guards.py` and pass the new values from `apps/api/config/settings/prod.py` (read `CSRF_TRUSTED_ORIGINS` from env there). Make sure `config/settings/ci.py` still starts (it uses mailpit through `allow_test_features`)
- [x] T005 [P] Make `apps/api/config/gunicorn.py` read `GUNICORN_WORKERS` (default 3), and set `timeout=60`, `graceful_timeout=30`, `max_requests=2000`, `max_requests_jitter=200` (research R8). Keep `gthread` × 4 and the warm-up hook. The Dockerfile `CMD` drops its `--workers 3` so the config decides

**Checkpoint:** `just verify --fast` green.

## Phase 3: US1 · The server can prove a commit is safe with one command (P1)

Independent test: `just gate` passes on a clean Ubuntu 24.04 machine with only Docker, git and `just`; 4 planted faults
each fail it and name the step.

- [x] T006 [P] [US1] Write a failing `apps/web/tests/unit/gate-parity.test.ts`: run `scripts/check-gate-parity.mjs` against a fixture workflow with one check missing from a fixture step list → it fails and names the command; with all present → it passes
- [x] T007 [US1] Write `scripts/gate/steps.sh`: an ordered list of `name|command` for parity, api-lint (`ruff check` + `ruff format --check`), api-types (mypy), api-migrations (`makemigrations --check --dry-run`), api-tests (pytest with `SEARCH_MODEL_DIR` and `REQUIRE_SEARCH_MODEL=1`), api-schema (`spectacular --validate --fail-on-warn`), web-lint, web-format (same prettier globs as ci.yml), web-types, web-unit, i18n, web-build, client-fresh (regenerate schema + auth + client, `git diff --exit-code -- packages/api-client`), e2e (`compose.ci.yml` up `--wait`, readiness curl, `pnpm --filter web e2e --workers=2`, logs on failure, down `-v`)
- [x] T008 [US1] Write `scripts/check-gate-parity.mjs`: parse `.github/workflows/ci.yml` job steps (api, web, contract, e2e); ignore setup lines (installs, apt, caches, uploads, version, checkout); fail when a check command has no matching command in `scripts/gate/steps.sh`. Accept `--workflow` and `--steps` for the test fixtures in T006
- [x] T009 [US1] Write `infra/docker/gate/Dockerfile`: `FROM mcr.microsoft.com/playwright:v<version from apps/web/package.json @playwright/test>-noble`; install pinned `uv` (copy from `ghcr.io/astral-sh/uv:<same pin as apps/api/Dockerfile>`), `uv python install 3.13`, `apt-get install ffmpeg libraqm0 git`, corepack-enabled pnpm from root `package.json` `packageManager`, and the Docker CLI + compose plugin (static, pinned) so E2E can drive the host daemon through the mounted socket. A unit check in T006's file also asserts the Playwright tag matches `package.json`
- [x] T010 [US1] Write `infra/docker/compose.gate.yml`: an override for `compose.ci.yml` that publishes `postgres` on `127.0.0.1:15432` and `redis` on `127.0.0.1:16379`, used by the API steps (project `moc-gate-svc`)
- [x] T011 [US1] Write `scripts/gate/run.sh` (runs inside the gate container): copy the read-only repo to `/work`; `uv sync --frozen --group dev`; `pnpm install --frozen-lockfile`; fetch the search model to the cache volume; start the gate services; run every step with timing, writing `.gate/<step>.log`; skip e2e if web-build failed; print the summary (data-model.md § Gate summary); exit 1 on any failure. A `trap` brings down both compose projects with `-v`
- [x] T012 [US1] Add `just gate` to `justfile`: exit 2 if Docker is missing; build the gate image (tag `moc-gate:<sha>`); run it with `--network host`, `-v /var/run/docker.sock`, the repo mounted read-only at `/repo`, and named cache volumes for uv/pnpm/model/playwright; pass through the exit code
- [x] T013 [US1] Run the parity check in the `contract` job of `.github/workflows/ci.yml` and in `just verify --fast` (`scripts/verify.*`)
- [x] T014 [US1] Run `just gate` on this branch in WSL `moc-ci` (Linux, Docker, no hub); fix until PASS; plant the 4 faults on a throwaway branch and record each result and the total time in `specs/014-production-ops/validation.md` (SC-001)

**Checkpoint:** commit `feat: deploy gate command (014 US1)`.

## Phase 4: US3 · Only safe things are reachable from the internet (P1)

Independent test: on the CI stack (production Caddyfile), refused paths 404, the header set is on documents, API,
admin and cards (not `/_next/static`), and the whole E2E suite has zero CSP violations.

- [x] T015 [P] [US3] Write a failing `apps/web/e2e/security-router.spec.ts`: header set (contracts/router.md) on `/`, `/hi`, `/api/v1/health/`, `/admin/login/`, one `/og/…` card; no CSP on a `/_next/static/` script; 404 for `/api/v1/internal/uploads/hook/`, `/cms-revalidate`, `/media/original_images/x.jpg`, `/media/documents/x.pdf`; `/media/videos/…` 200 in CI (serve mode)
- [x] T016 [P] [US3] Add a CSP-violation guard to the Playwright base fixture (`apps/web/e2e/fixtures.ts`, or create it and switch the specs' imports): an init script records `securitypolicyviolation` events, and `page.on("console")` catches "Content Security Policy" messages. The test fails after each case with the list of violations
- [x] T017 [P] [US3] Write a failing `apps/web/tests/unit/maintenance-page.test.ts`: `infra/docker/caddy/maintenance/index.html` has `lang="en"` and `lang="hi"` blocks with the plan's strings, no `<script>`, and AA contrast for its light and dark colours (reuse the helper in `tests/unit/tokens-contrast.test.ts`)
- [x] T018 [US3] Write `infra/docker/caddy/maintenance/index.html`: inline CSS with brand colours from `src/styles/tokens.css`, `prefers-color-scheme` dark, the en then hi text (plan § en/hi strings), and a "Try again" plain link to `/`
- [x] T019 [US3] Write `infra/docker/caddy/video-serve.caddy` (the HLS/VTT rules moved from `Caddyfile.dev`, which keeps its own copy) and `video-refuse.caddy` (`handle /media/videos/* { respond 404 }`)
- [x] T020 [US3] Write `infra/docker/caddy/Caddyfile.prod` per contracts/router.md and research R3, R4, R7: the route table, `import video-{$MOC_SELF_HOSTED_VIDEO:refuse}.caddy`, the header set on every response except `/_next/static/*`, the exact CSP text from R4, `-Server`, `/api/*` `Cache-Control: private, no-store` when not set, `/media/images/*` immutable, and `handle_errors 502 503 504` serving the maintenance page with 503, `Retry-After: 60`, `no-store`
- [x] T021 [US3] Switch `infra/docker/compose.ci.yml` Caddy to `Caddyfile.prod` with the snippets and the maintenance folder mounted and `MOC_SELF_HOSTED_VIDEO=serve`; add `caddy validate` of `Caddyfile.prod` (both modes) to the `contract` job and to `scripts/gate/steps.sh` (step `router-config`)
- [x] T022 [US3] Run `just e2e-ci`; fix every CSP violation by adjusting the policy only where a real use needs it (confirm `s.ytimg.com`, Wagtail admin, allauth redirects), and record each change in research R4. Then `just lcp-compare main` and record the per-script byte comparison (it must be unchanged) in `validation.md` (SC-003, SC-004, SC-005)

**Checkpoint:** commit `feat: production router with security headers and CSP (014 US3)`.

## Phase 5: US2 · The server can run, update and roll back the live site (P1)

Independent test: `just prod-smoke` is healthy within 5 min with throwaway values; `--unsafe` gives 5 refusals;
`--rollback` is healthy within 2 min.

- [x] T023 [P] [US2] Write a failing `apps/api/core/tests/test_migration_state.py`: an applied migration missing from the code is reported, and `--check-runnable` exits 1 naming it; when the state matches it exits 0
- [x] T024 [P] [US2] Write a failing `apps/api/core/tests/test_setup_site.py`: after `setup_site` there are a home page (en+hi), legal pages, menus, footer, donate and about pages, and the courses and Answers section pages; zero courses, Questions, non-staff users, likes, donation reports, and no UPI ID. Running it twice changes nothing. Also every demo seed (`seed_courses`, `seed_engagement`, `seed_donations`, `seed_videos`, `seed_ytsync`, `seed_search_volume`, `seed_demo`) raises `CommandError` with `MOC_ENFORCE_PROD_CHECKS=True`
- [x] T025 [US2] Implement `apps/api/core/management/commands/migration_state.py` (R11)
- [x] T026 [US2] Implement `apps/api/core/management/commands/setup_site.py` (R10: calls `seed_cms`, `ensure_courses_index`, `ensure_answers_index`, all in one transaction) and add the production guard to each demo seed command
- [x] T027 [US2] Write `infra/docker/compose.prod.yml` per research R8 and contracts/env-prod.md: services caddy (Caddyfile.prod, refuse mode), web, api (gunicorn only, no migrate), worker (`-c ${CELERY_CONCURRENCY:-2} --max-tasks-per-child 500`), worker-video, beat, tusd (hook URL with `${TUSD_HOOK_SECRET}`), redis (password, AOF, `volatile-lru`, 384mb), cloudflared (pinned, `tunnel --no-autoupdate --metrics 0.0.0.0:2000 run`, token env). Required variables use `${VAR:?…}`. Long-syntax binds with `create_host_path: false`. `mem_limit`, `restart: unless-stopped`, json-file 10m×5, health checks, users as in R8, images `moc-*:${MOC_TAG:?}` with `build:` sections and prod build args. Comment the two non-root exceptions
- [x] T028 [US2] Write `infra/docker/.env.prod.example` with every row of contracts/env-prod.md: names, purposes and sources, empty values, and a header saying it is for the apps VM only, mode 600
- [x] T029 [US2] Write `infra/docker/compose.prod-test.yml` (R14): a throwaway `pgvector/pgvector:pg17` with `ci/init-extensions.sql`, `DATABASE_URL` pointed at it, cloudflared under profile `never`, media folders as temp bind paths, Caddy published on `127.0.0.1:8090`
- [x] T030 [US2] Write `scripts/prod/guard-host.sh` (R13: refuse on MINGW/MSYS/Cygwin, WSL `/proc/version`, a missing env file or one not mode 600) and `scripts/prod/tag.sh` (commit plus the next free `vYYYY.MM.DD[-N]` in IST, applied to all three images)
- [x] T031 [US2] Add recipes to `justfile` per contracts/recipes.md: `build-prod`, `up-prod tag`, `migrate-prod tag`, `rollback tag` (image existence + `migration_state --check-runnable` with that image, then up), `setup-site`, `restore-check target_url` (needs US5), and `prod-smoke *args`. Recipes read `MOC_PROD_ENV_FILE` (default `/etc/moc/prod.env`)
- [x] T032 [US2] Write `scripts/prod/smoke.sh` (R14): generate throwaway secrets into `.prod-smoke/env` (git-ignored, deleted at the end); build with tag `prod-test`; up with the test override; `setup_site`; check health, home, `/courses`, `/api/v1/health/`, the header set, the private 404s (including `/media/videos/x`), and the maintenance 503 with web stopped; the test database stopped for 20 s (a page shows the localized error page, `/api/v1/health/` reports the database down, and everything recovers with no container restart); time to healthy. `--unsafe`: 5 runs, each with one planted bad value (debug on, mailpit host, dummy social, short secret, missing media folder), each expecting a refusal with the variable named. `--rollback`: tag a second build, roll back, time to healthy. `--url URL`: only the HTTP checks, read-only. Always tears down
- [x] T033 [US2] Run `just prod-smoke`, `--unsafe` and `--rollback`; fix until green; record the times and refusals in `validation.md` (SC-002, SC-009)

**Checkpoint:** commit `feat: production stack, recipes and smoke test (014 US2)`.

## Phase 6: US4 · Real people receive the site's emails (P2)

Independent test: production settings refuse every non-real mail setup (T003/T004). With the Owner's Brevo test
sender, a sign-up code reaches Gmail within 60 s.

- [x] T034 [P] [US4] Write a failing test in `apps/api/accounts/tests/test_tasks.py` that `send_email` retries on `smtplib.SMTPServerDisconnected` and `SMTPDataError` (as `OSError`) and logs a permanent failure with the task id and the template name, not the full address (masked `a***@domain`). Add it if the retry/log behaviour differs
- [x] T035 [US4] Adjust `apps/api/accounts/tasks.py` logging for the masked address (FR-020) if T034 shows it is needed
- [x] T036 [US4] Write `docs/runbooks/production-email.md`: the Brevo account (free plan, 300/day, approval), the SMTP key, the `EMAIL_URL` format, the sender domain (Brevo DKIM records, SPF `include:spf.brevo.com`, DMARC `p=none` → `quarantine` after 2 clean weeks, the `rua` address), the test send and the Gmail "show original" check, and the limits and what happens when they are reached
- [x] T037 [US4] (owed to Part B: no Brevo account or domain yet; recorded in validation.md) If the Owner's Brevo account exists: run the SC-006 check with the production stack (`prod-smoke` env plus the real `EMAIL_URL`, held only in `.prod-smoke/env` and deleted afterwards) and record it. Otherwise record SC-006 as owed to Part B in `validation.md`

**Checkpoint:** commit `feat: production email settings and runbook (014 US4)`.

## Phase 7: US5 · A restored backup can be checked automatically (P2)

Independent test: `restore_check` passes on a full copy and fails on 3 planted damages.

- [x] T038 [P] [US5] Write a failing `apps/api/core/tests/test_restore_check.py`. Add a second database alias `restore` to `config/settings/test.py` (same server, `TEST.NAME=test_restore`) so pytest-django creates and migrates it, and mark the tests `@pytest.mark.django_db(databases=["default", "restore"])`. Seed the same rows into both, then damage the copy (`CREATE DATABASE … TEMPLATE` is avoided: it fails while the test connection is open). The command's `--target` receives the alias's URL. Cases: full copy → PASS, exit 0; delete 10% of a table's rows → FAIL `short`; drop a table → FAIL `missing`; delete the newest `django_migrations` row → FAIL migrations; output has no row values (assert seeded emails and names are absent); `--json` shape per contracts/restore-check.md; bad URL → exit 2
- [x] T039 [US5] Implement `apps/api/core/restore.py` (pure comparison: counts, tolerance `max(min_diff, tolerance × live)`, migration diff, content reads) and `apps/api/core/management/commands/restore_check.py` (read-only connections via `options='-c default_transaction_read_only=on'`, a temporary DB alias, table output, `--json`, exit codes)
- [x] T040 [US5] Add the `restore-check` recipe (T031) and a one-off-container form for the server; document it in `docs/09-ops.md` § Backups

**Checkpoint:** commit `feat: restore check for the monthly drill (014 US5)`.

## Phase 8: US6 · Anyone can set up, deploy and hand over from written steps (P3)

- [x] T041 [P] [US6] Write `docs/runbooks/production-deploy.md`: first deploy (env file from the template, `build-prod`, backup, `migrate-prod`, `up-prod`, `setup-site`, `createsuperuser`, TOTP enrolment, `grant_role`, the Site settings UPI ID), routine deploy, rollback (and when to restore the backup instead), reading logs, the post-go-live checks (search consoles, Sharing Debugger, Rich Results, real-phone UPI)
- [x] T042 [P] [US6] Update `docs/runbooks/social-login-setup.md` with the production callback URLs `https://<domain>/accounts/{google,facebook}/login/callback/`, publishing the Google consent screen, the Facebook Live mode, the privacy, terms and data-deletion URLs on the real domain, and the variables living only in the VM's `.env`
- [x] T043 [US6] Update `docs/09-ops.md` to match the Contract and this slice: Redis `volatile-lru` (fixes `allkeys-lru`), limits table, gate, email, recipes, GlitchTip not used, the router file names
- [x] T044 [US6] Coordination PR in `malaydpr2008/home-cloud` (`docs/07-coordination.md`, our rows plus the Log only): a Log row (owner 2026-11-10: deploy first; slice 014 started; R5/R7 planned paths); new requests for the Email row change to Brevo (Owner + Server), the domain (O8, Owner), the sign-in and YouTube keys plus callbacks (Owner + Server), and the gate VM size (for R8, *unverified*)
- [x] T045 [US6] When Part A merges: a second coordination PR with a Log row listing the delivered paths for R5 and R7 (they become Done after Part B) and the Part B steps from `quickstart.md`

**Checkpoint:** commit `docs: production runbooks and coordination (014 US6)`.

## Phase 9: Polish

- [x] T046 Add a "Production (slice 014)" section to `CLAUDE.md` (recipes, the Caddyfile split, documents-only headers, CSP fixture, `setup_site`, `restore_check`, the build-prod refusal)
- [x] T047 (checks: clean Linux gate PASS at 53aae2f = every CI check incl. E2E; local E2E behind Caddyfile.prod; verify --fast; lcp-compare; prod-smoke) `just verify` (full), then `/slice-wrapup` (validation.md, roadmap status "🟨 waiting for server (Part B)", PR with `full-ci`)

## Dependencies

- Phase 2 → US2, US4. US3 → US2 (the prod stack uses `Caddyfile.prod`) and the gate's `router-config` step. US5 →
  the `restore-check` recipe in US2's T031 (add it when US5 lands). US6's T044 can go any time (do it first, right
  after the kickoff, so the server agent can start).
- Build order: Phase 2 → US1 → US3 → US2 → US4 → US5 → US6 → Polish.

## Parallel opportunities

- T003 ∥ T005; T006 ∥ T009 ∥ T010; T015 ∥ T016 ∥ T017; T023 ∥ T024; T034 ∥ T038; T041 ∥ T042.

## Implementation strategy

MVP = US1 + US3 + US2, which delivers R7 and R5 and unblocks the server's gate and first deploy. US4–US6 complete
go-live readiness. Part B (SC-008) is the server agent's, and the roadmap shows "waiting for server" until it is logged.

## Phase 10: Convergence

- [x] T048 Run Redis as the image's `redis` user in `infra/docker/compose.prod.yml` (the `sh -c` command bypasses the entrypoint's privilege drop) per FR-008 (partial)
- [x] T049 Record in `validation.md` that the maintenance page's 503 behaviour is proven by `prod-smoke` (web stopped), while CI and the gate check its content and the router config per FR-017 (partial)
