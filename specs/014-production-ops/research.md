# Research: Production Ops, App Side (Slice 014)

Decisions for the plan. Each: Decision, Rationale, Alternatives considered. Facts marked *unverified* are checked
during implementation and recorded in `validation.md`.

## R1. The gate runs every step inside one pinned container image

**Decision:** `just gate` builds `infra/docker/gate/Dockerfile` (base: the official Playwright image at the exact
version in `apps/web/package.json`, Ubuntu 24.04 with Node and browsers; adds pinned `uv`, Python 3.13 through uv,
`pnpm` through corepack from `packageManager`, `ffmpeg`, `libraqm0`). `scripts/gate/run.sh` runs inside it with
`--network host`, the repo bind-mounted read-only and copied to a scratch directory (so no step writes into the clone),
and the search model fetched by `apps/api/search/fetch_model.sh` into a cache volume. Throwaway PostgreSQL (pgvector) and
Redis come from `compose.ci.yml` plus a small override `infra/docker/compose.gate.yml` that publishes them on
`127.0.0.1:15432/16379` (the same ports the GitHub workflow uses). E2E brings up the full `compose.ci.yml` stack under
its own project name. A `trap` removes every container, volume and network the gate created.

**Rationale:** The VM then needs only Docker, git and `just` (R7). Tools and browsers are identical on every run and
match the GitHub runner. Host networking keeps `CI_SITE_URL=http://127.0.0.1:8080`, which is baked into the CI web
build, so no E2E change is needed.

**Alternatives:** Installing uv, Node and pnpm on the VM host is allowed by R7, but it needs `sudo apt` for ffmpeg,
libraqm and Playwright system libraries, and it drifts as Ubuntu images change. Running each check in the app's own
`dev` image fails because that image has no Node, and the web image has no Python.

## R2. One step list and a parity check stop gate/CI drift

**Decision:** `scripts/gate/steps.sh` defines the gate's steps (name + command). `scripts/check-gate-parity.mjs` reads
`.github/workflows/ci.yml`, collects every check command (`run:` lines of the api, web, contract and e2e jobs, minus
setup lines such as installs, caches and uploads), and fails if one has no gate step with the same command. It runs in
`just verify --fast`, in the CI contract job, and as the gate's first step.

**Rationale:** FR-004. Changing the GitHub workflow to call the gate script would make the dev CI slower and serial
(one container), and the workflow's job split and caching are worth keeping.

**Alternatives:** A human checklist (forgotten); generating the workflow from the step list (too clever for one file).

## R3. Security headers live in the production Caddyfile, documents only

**Decision:** `infra/docker/caddy/Caddyfile.prod` sets the security headers for every response **except**
`/_next/static/*`, which gets only its long cache lifetime and `X-Content-Type-Options` (Next already sends it there).
The header set: `Content-Security-Policy` (R4), `Strict-Transport-Security: max-age=31536000` (no `preload` and no
`includeSubDomains` until the domain is bought and the Owner decides), `X-Content-Type-Options: nosniff`,
`Referrer-Policy: strict-origin-when-cross-origin`, `X-Frame-Options: SAMEORIGIN`,
`Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), interest-cohort=()`, and
`-Server`. `fullscreen` stays allowed for the video player.

**Rationale:** One place covers web pages, the API, the admin, media and card images, and it can be tested with plain
HTTP requests. **Header bytes count in the home JS budget**: Lighthouse's transfer size includes response headers, and
CI measures about 153,563 of 153,600 B. A ~700 B CSP on each of the 8 home scripts would add ~5.6 KB (the same effect
seen with `X-Robots-Tag` in slice 008). A CSP on a script response has no effect anyway: the policy of the document
governs.

**Alternatives:** `next.config` `headers()` covers only the web app and repeats work for the API and admin. Cloudflare
Transform Rules would put the policy outside the repo, untested.

## R4. Content security policy: static pages mean no nonces

**Decision:**

```
default-src 'self';
script-src 'self' 'unsafe-inline' https://www.youtube.com https://s.ytimg.com;
style-src 'self' 'unsafe-inline';
img-src 'self' data: blob: https://i.ytimg.com;
media-src 'self' blob:;
font-src 'self';
connect-src 'self';
frame-src 'self' https://www.youtube-nocookie.com https://www.youtube.com;
frame-ancestors 'self';
form-action 'self' https://accounts.google.com https://www.facebook.com https://m.facebook.com https://web.facebook.com;
base-uri 'self';
object-src 'none';
manifest-src 'self';
worker-src 'self' blob:
```

The policy is enforced, not report-only. Every E2E test fails on a CSP violation (R6), so the whole E2E suite (about
all main pages, en/hi, sign-in, admin sign-in, video, donate, search) proves SC-004.

**Rationale:** Public pages are ISR (static HTML cached and reused), so a per-request nonce is impossible. Next's
bootstrap (`self.__next_f.push`) and the shell script are inline, so `'unsafe-inline'` is required for scripts. The
policy still blocks every other origin, plugins, `<base>` hijacking, foreign form posts and framing by other sites.
Origins come from the code: `www.youtube.com/iframe_api` and its widget script (`s.ytimg.com`, *unverified*: kept only
if the player E2E needs it), `www.youtube-nocookie.com` player frames, `i.ytimg.com` posters in block #VideoEmbed and
JSON-LD. Social sign-in posts to our own `/_allauth/` and then **redirects** to Google or Facebook; Chrome applies
`form-action` to redirects after a form post, so both provider hosts are listed. On a phone Facebook sends `www.facebook.com` on to `m.facebook.com` (and in some regions `web.facebook.com`), so those are listed too (found on the live site 2026-11-21: without them the Facebook button did nothing on Android Chrome). `upgrade-insecure-requests` is left
out: Cloudflare forces HTTPS already, and on the plain-HTTP CI stack it would rewrite same-origin requests to https and
break the E2E run.

**Alternatives:** Hashes (`'sha256-…'`) for inline scripts change with every page's flight data. A dynamic,
nonce-based render would remove ISR and break the LCP budget.

## R5. CI and production share one Caddyfile; only video serving differs

**Decision:** Split the router config into `Caddyfile.prod` (complete production router) plus two tiny imported
snippets: `video-refuse.caddy` (`/media/videos/*` → 404) and `video-serve.caddy` (the HLS rules from the dev file).
The file imports `video-{$MOC_SELF_HOSTED_VIDEO:refuse}.caddy`. `compose.ci.yml`'s Caddy switches from `Caddyfile.dev`
to `Caddyfile.prod` with `MOC_SELF_HOSTED_VIDEO=serve` (the playback E2E needs HLS). `compose.dev.yml` keeps
`Caddyfile.dev` (dev HMR needs `eval` and a websocket the CSP would block).

**Rationale:** E2E and Lighthouse then measure the real production router (headers, CSP, card route, refused paths).
Only the one path the Contract forbids differs, and it is a parse-time switch, visible in the file name.

**Alternatives:** A separate CI Caddyfile (two copies drift); serving video in production (forbidden, ADR-0002).

## R6. A CSP violation fails any E2E test

**Decision:** The Playwright base fixture listens for `console` messages and `securitypolicyviolation` events
(installed by an init script) and fails the test on any violation. `e2e/security-router.spec.ts` checks the header set
on a page, an API response, an admin page and a card; that `/_next/static` carries no CSP; and that each private path
answers 404.

**Rationale:** SC-003 and SC-004 with no new test infrastructure.

## R7. The maintenance page is Caddy's error handler

**Since 2026-12-10:** Caddy first tries to connect for 20 s (`lb_try_duration`), because every deploy showed this page
for some seconds while a container was replaced. The page comes only when the wait wasn't enough.

**Decision:** `handle_errors 502 503 504` serves `infra/docker/caddy/maintenance/index.html` with status 503 and
`Retry-After: 60`, `Cache-Control: no-store`. The page is static HTML with inline CSS (brand colours from the tokens,
light and dark through `prefers-color-scheme`), no JavaScript, with English and Hindi text one after the other and
`lang` attributes on each block.

**Rationale:** FR-016. It must work when the web app is down, so it can't come from Next or next-intl. The strings are
written in both languages inside the file (a documented exception to "all strings through next-intl"), and a unit test
checks both languages are present.

## R8. Production stack details

**Decision:**
- **Images:** built on the server by `just build-prod` from `compose.prod.yml` `build:` sections; tagged
  `moc-{api,api-video,web}:{commit}` and `:vYYYY.MM.DD` (`-2`, `-3` if the date tag already exists that day). Compose
  reads `MOC_TAG`. The web build gets `NEXT_PUBLIC_SITE_URL`, `SEO_INDEXABLE=true`, `NEXT_PUBLIC_DEV_ROUTES=false`.
- **Folders:** media, video originals and uploads are long-syntax bind mounts with `create_host_path: false`, so the
  stack refuses to start when a folder is missing (FR-007). `exports` stays a named volume (small, temporary files).
- **Redis:** `redis:7-alpine` (pinned minor), `--requirepass ${REDIS_PASSWORD}`, `--appendonly yes`,
  `--maxmemory 384mb`, `--maxmemory-policy volatile-lru`. Only keys with an expiry are evicted: Django cache keys always
  have one, Celery's queue lists never do. `allkeys-lru` (09-ops) could evict queued jobs, so it is replaced and the
  doc corrected.
- **Limits** (`mem_limit`, fit the 32 GB budget with PostgreSQL's 4–6 GB): api 3 GB, worker 2 GB, worker-video 2.5 GB,
  web 1 GB, beat 384 MB, redis 512 MB, caddy 256 MB, tusd 256 MB, cloudflared 128 MB. Total ≈ 10 GB.
- **Users:** api, workers, beat run as `app` (999); tusd 999; web `node`; redis `redis` (image default). **Exceptions,
  documented:** Caddy's image runs as root to bind :80 (it binds only inside the container network, no published
  port); cloudflared's image is distroless and runs as `nonroot`.
- **Restarts and logs:** `restart: unless-stopped`; `json-file` logs, `max-size: 10m`, `max-file: 5` on every service.
- **Health:** existing checks (api `/api/v1/health/live/`, web `/healthz`, Celery ping, Caddy admin); the API
  readiness URL `/api/v1/health/` is what the server's uptime check calls. Redis uses `redis-cli -a … ping`. cloudflared
  has no shell; its `--metrics 0.0.0.0:2000` `/ready` is checked by the server (exception, documented).
- **No migrations on start:** `api` starts gunicorn only; `just migrate-prod` runs migrations as a one-off container
  after the backup (Contract deploy steps).
- **Gunicorn:** `GUNICORN_WORKERS` (default 3) × `gthread` 4 threads (measured in slice 010), `timeout 60`,
  `graceful_timeout 30`, `max_requests 2000` with jitter 200 (bounds slow leaks; each restart reloads the search model
  once, about 2 s, *unverified* on the server). Celery: default worker `-c 2 --max-tasks-per-child 500`; video worker
  unchanged.

**Alternatives:** Docker named volumes for media (backups need host paths, Contract "Storage" row); Kubernetes or
Swarm (no gain on one host, constitution VIII).

## R9. Production email: Brevo through the existing `EMAIL_URL`

**Decision:** `EMAIL_URL=smtp+tls://<login>:<smtp key>@smtp-relay.brevo.com:587` and
`DEFAULT_FROM_EMAIL="Malay Online Classes <no-reply@<domain>>"`. The production guard is extended: reject a mail host
of `mailpit`, `localhost`, `127.0.0.1` or anything ending `.local`; reject a sender whose domain isn't the site's host
or a parent of it. Sending already retries (`accounts.tasks.send_email`: `autoretry_for=(OSError,)`, which covers
`smtplib.SMTPException`, 5 retries with backoff). The runbook covers the Brevo account, the sender domain (Brevo's
DKIM records, SPF include, a DMARC record starting at `p=none` and moving to `quarantine` after two clean weeks) and a
test send.

**Rationale:** Owner's choice (2026-11-10). Brevo's free plan sends 300 emails a day over SMTP with no card, the
highest daily limit among free providers. No new dependency.

**Alternatives:** Resend free (100/day, 3,000/month): lower daily cap. Gmail SMTP: sender would be `@gmail.com`, which
can't align with the site's domain, and it needs an app password on a personal account. Amazon SES: needs a card.
Mailjet free: 200/day.

## R10. `setup_site`: production content without demo data

**Decision:** A new management command `setup_site` (core app) runs `seed_cms` (home, legal, donate, about, menus,
footer) and creates the courses and Answers section pages (`ensure_courses_index`, `ensure_answers_index`) with no
course, Question, user, like, donation report or UPI ID. It is idempotent. The existing demo seeds keep refusing
production where they already do (`seed_qa`), and the ones that don't (`seed_courses`, `seed_engagement`,
`seed_donations`, `seed_videos`, `seed_ytsync`, `seed_search_volume`, `seed_demo`) gain the same guard.

**Rationale:** FR-024. Today the section pages are only created by the demo seeds.

## R11. Rollback safety: compare migrations, refuse when the database is ahead

**Decision:** `manage.py migration_state --check-runnable` (core app) lists applied migrations that the running image
doesn't contain. `just rollback <tag>` runs it with the target tag's image first and refuses (naming the migrations) if
the database is ahead, pointing to the runbook (restore the pre-deploy backup, which the server agent does). It also
refuses when the tag's images don't exist locally.

**Rationale:** Spec edge case "a rollback crosses a migration". Old code against a newer schema can fail in subtle
ways. Most deploys have no migration, so most rollbacks are allowed.

## R12. Restore check: compare with live, with a small tolerance

**Decision:** `manage.py restore_check --target <url>` (core app) registers a second, **read-only** connection
(`default_transaction_read_only=on`; the live one is also opened read-only for the check) and compares:
1. **Migrations:** the restored `django_migrations` set equals live's set (a deploy between backup and drill is
   reported as a warning only if every missing one is newer than the backup's newest migration).
2. **Row counts** for every model in the project's own apps (plus Wagtail pages, revisions, images, documents and
   auth users, counted, never read): restored count within `max(5, 2%)` of live. Empty restored tables with live rows
   always fail.
3. **Content:** a live course, lesson and Question page (if any exist) and the site settings load through the ORM on
   the restored copy, and their latest revision's JSON parses.

Output: one line per table (`name live restored result`) and a final `RESTORE CHECK: PASS|FAIL (n problems)`; exit
code 0/1. No field values are printed. `--json` gives the same as JSON for the server's log.

**Rationale:** The drill restores last night's backup while live keeps changing, so exact counts can't match. A
2% tolerance catches missing tables and lost days of data. Reading through Django's own models covers every app
without a hand-kept table list.

**Alternatives:** A manifest written at backup time: not the same snapshot as the dump; adds a step to the server's
backup job.

## R13. `build-prod` refuses on the first PC

**Decision:** The recipe refuses unless `MOC_PROD_ENV_FILE` (default `/etc/moc/prod.env`, the server's real file) exists
and is mode 600, and refuses on Windows (Git Bash) and inside WSL (`/proc/version` mentions Microsoft).

**Rationale:** D16: the first PC never builds production images. A mistake should fail loudly, even though the server
would never deploy an image it didn't build.

## R14. Testing the production stack on the first PC

**Decision:** `infra/docker/compose.prod-test.yml` (override, test only) adds a throwaway pgvector PostgreSQL 17 and
puts cloudflared behind a profile that is never enabled. `scripts/prod/smoke.sh` (`just prod-smoke`) starts
`compose.prod.yml` + the override with generated throwaway secrets (never written to the repo), runs `setup_site`,
then checks: every service healthy; home, course index, API health through Caddy; header set; private paths 404;
maintenance page 503 with the web service stopped; then it tears down. `just prod-smoke --unsafe` runs the 5 planted
unsafe-setting cases (SC-002) and expects each to refuse to start. On the server, `just prod-smoke --url https://…`
runs only the read-only HTTP checks against the live site.

**Rationale:** Part A must be proven without the server. The images it builds locally are labelled `prod-test` and
never pushed anywhere.

## R15. No new runtime service, dependency or endpoint

GlitchTip is out (owner, 2026-11-10). Umami is slice 015. No web dependency, no API endpoint, no OpenAPI change, no
model or migration.
