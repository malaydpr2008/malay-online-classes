# Feature Specification: Production Ops, App Side (Slice 014)

**Feature Branch**: `014-production-ops`

**Created**: 2026-11-10

**Status**: Draft

**Input**: User description: "Slice 014 · Production ops (app side). Roadmap brief: compose.prod.yml, cloudflared, Caddy prod
config with security headers and CSP, gunicorn tuning, backups with a restore script, GlitchTip, Uptime Kuma, log
rotation, a runbook. Acceptance: the public URL is served through the tunnel, a backup restore drill succeeds, and an
outage alert fires. Scope narrowed by the home-cloud Contract (version 3): this repo builds the app side only (requests
R5 and R7, the restore check, production email, runbooks); the server agent owns the host, PostgreSQL, backups, the
tunnel, alerts, deploys and the deploy-gate VM. Owner 2026-11-10: deployment comes before the institute slices; email
uses the recommended free SMTP provider (Brevo). Constraints: see constitution I–IX." (see `docs/08-slice-roadmap.md`
§ 014, `docs/09-ops.md`, home-cloud `docs/07-coordination.md`)

## Clarifications

### Session 2026-11-10

- Q: Should slice 014 add error tracking (GlitchTip) to production now? → A: Not now. Errors go to service logs; it can
  be added later without touching the web bundle.
- Q: Which email provider? → A: Brevo free plan (owner, 2026-11-10), through the existing email variable.
- Q: Are the remaining scope choices (Part A / Part B split, no demo content in production, maintenance page) approved?
  → A: Yes (owner, 2026-11-10: "rest is also approved").

## Actors and terms

- **Owner:** Malay. Buys the domain, creates provider accounts (Brevo, Google, Facebook, Cloudflare), approves.
- **Server agent:** the second agent on the Ubuntu server (home-cloud repo). Builds images, holds every production
  secret, runs the deploy gate, deploys, backs up, watches uptime. It never receives anything from the first PC except
  through GitHub.
- **Visitor / Learner:** the public. They notice this slice only through a site that is up, fast, safe and sends email.
- **Tested commit:** a commit on `main` that passed the server's deploy gate. Only tested commits go live.
- **Part A / Part B:** Part A is what this repo builds and proves without the server. Part B is the roadmap's acceptance
  run on the server by the server agent, using Part A's files.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The server can prove a commit is safe with one command (Priority: P1)

The server agent clones a commit of the app repo into a fresh throwaway Linux machine that has only Docker, git and the
command runner installed. It runs one command. The command installs the pinned tools it needs, runs every check the
development CI runs (except the speed measurements), prints a short summary, and exits with failure if anything failed.

**Why this priority**: Nothing can be deployed until the server's own gate exists (Contract: "what may be deployed"), and
the gate can't be built until this command exists (request R7). It blocks every other step of going live.

**Independent Test**: Run the command on a clean Ubuntu 24.04 machine (no database hub, no Windows paths, no secrets) on
`main`: it passes. Introduce one failing test, one lint error, one missing migration or one stale generated client on a
throwaway branch: each makes it exit non-zero and names the failed step.

**Acceptance Scenarios**:

1. **Given** a fresh machine with only Docker, git and the runner, **When** the gate runs on a good commit, **Then** it
   runs lint, types, migration check, API tests, web unit tests, translation completeness, web build, generated-client
   check and the browser tests on throwaway services, prints one line per step with its result and time, and exits 0.
2. **Given** any single step fails, **When** the gate finishes, **Then** it exits non-zero, the summary names the failed
   step, and the remaining steps' results are still shown (it does not hide later failures).
3. **Given** the gate runs, **When** it needs services, **Then** it uses only its own throwaway database and cache and
   removes them afterwards, uses no secret, and reaches the network only for package and image downloads.

---

### User Story 2 - The server can run, update and roll back the live site (Priority: P1)

The server agent fetches a tested commit, builds the images on the server, backs up the database, applies migrations
and starts the site, using the production stack definition, a filled-in copy of the variables template, and the
production recipes. If health checks fail it keeps (or returns to) the previous images with one command.

**Why this priority**: This is request R5 and the core of going live.

**Independent Test**: On the first PC, start the production stack with throwaway values (a throwaway database, a dummy
tunnel token, the CI images). Every service becomes healthy, pages and the API answer through the router, the workers
run jobs, and the stack refuses to start with a missing or unsafe variable. Roll back to a previous tag and the older
images run.

**Acceptance Scenarios**:

1. **Given** a variables file filled from the template, **When** the stack starts, **Then** all services become healthy
   and the site answers on the router: home page, API health (database and cache OK), a course page.
2. **Given** a required variable is missing or unsafe (debug on, a test email backend, a dummy social provider, a weak
   secret), **When** the stack starts, **Then** it refuses to start and names the problem.
3. **Given** images built from a commit, **When** they are tagged, **Then** each image carries the commit and the date
   tag `vYYYY.MM.DD`, and a rollback command can start any previous tag without rebuilding.
4. **Given** any container, **When** it runs, **Then** it runs as a non-root user (except where the image's own design
   needs it and that is written down), restarts after a crash or reboot, and its logs rotate so they can't fill the disk.
5. **Given** the server has 32 GB of RAM shared with PostgreSQL, **When** the stack runs, **Then** each service has a
   memory limit that fits the resource budget in `docs/09-ops.md`.

---

### User Story 3 - Only safe things are reachable from the internet (Priority: P1)

A Visitor's browser receives security headers on every response. Private paths (internal endpoints, the cache-refresh
signal, original uploads, raw documents, self-hosted video files) answer "not found" through the router. Static assets
and images carry long cache lifetimes; personal API responses are never cached.

**Why this priority**: The tunnel makes the router public. A missing rule here is a live leak (constitution VI), and
serving self-hosted video through the tunnel would break Cloudflare's free-plan terms (ADR-0002).

**Independent Test**: Against the production router with throwaway values: every refused path answers 404, every page
response carries the full header set, the content security policy produces zero violations on the main pages (home,
catalog, course, video lesson with the YouTube player, answers, donate, search, sign-in, admin sign-in), and the
performance budgets still pass.

**Acceptance Scenarios**:

1. **Given** any response, **When** it reaches the browser, **Then** it carries: a content security policy, strict
   transport security, no-sniff, a referrer policy, a framing rule, and a permissions policy that turns off unused
   device features.
2. **Given** the main pages, **When** they load and are used (play a YouTube video, open search, copy the UPI ID, sign
   in), **Then** the browser reports no policy violation.
3. **Given** a request for `/media/videos/…`, `/media/documents/…`, `/media/original_images/…`, `/api/v1/internal/…` or
   `/cms-revalidate`, **When** it arrives through the router, **Then** the answer is 404.
4. **Given** a preview-card request `/og/…`, **When** the card was drawn before, **Then** the router serves the file;
   otherwise the API draws it (same behaviour as the CI stack).
5. **Given** the web app is down or restarting, **When** a Visitor opens a page, **Then** they see a short bilingual
   (en/hi) "we'll be back shortly" page instead of a raw error.

---

### User Story 4 - Real people receive the site's emails (Priority: P2)

A Learner signs up and receives the verification code by email within a minute. Password reset, account deletion
notices, the instructor's question email and admin alerts arrive the same way. Mail comes from the site's own domain
and passes the receivers' sender checks, so it lands in the inbox.

**Why this priority**: Sign-up cannot work for the public without it (Contract item O7). It depends on the domain (O8),
so it can't be finished before the domain exists, but the app side can be ready.

**Independent Test**: With a test account at the provider and a test sender, a production-settings stack sends a
sign-up code that arrives at a real mailbox. A setting that would silently drop or print mail instead of sending it
stops production from starting.

**Acceptance Scenarios**:

1. **Given** production settings, **When** the email setting points to a console, file, in-memory or development mail
   catcher, **Then** the site refuses to start.
2. **Given** the provider's SMTP details in the variables file, **When** a Learner signs up, **Then** the code email
   arrives in a real inbox (Gmail checked) within 60 seconds, in the Learner's language, from `no-reply@<domain>`.
3. **Given** the domain is bought, **When** the Owner follows the email runbook, **Then** the sender domain passes SPF,
   DKIM and DMARC (checked with a receiving mailbox's "show original").
4. **Given** the provider's daily limit is reached or the provider is down, **When** an email is due, **Then** the job
   retries later and the failure is logged; the page the Learner sees still says what to do next.

---

### User Story 5 - A restored backup can be checked automatically (Priority: P2)

Every month the server restores last night's backup into a separate test database. It runs the app's restore check,
which compares the restored copy with the live database (or with a saved list of counts) and says clearly whether the
copy is complete and usable.

**Why this priority**: "Zero data loss, proven by a monthly restore drill" is a vision success metric. The server owns
the backup itself; only the app knows which data must be there.

**Independent Test**: Restore a dump of a seeded database into a second database and run the check: it passes. Delete
rows from one key table, or leave out the last migration, and it fails and names what differs.

**Acceptance Scenarios**:

1. **Given** a complete restored copy, **When** the check runs, **Then** it reports every migration applied, row counts
   for the key tables within tolerance of the source, and published content readable (a course, a lesson, a Question,
   site settings), and exits 0.
2. **Given** a damaged copy (missing rows, missing table, older migration state), **When** the check runs, **Then** it
   exits non-zero and lists each problem.
3. **Given** the check runs on the server, **When** it connects, **Then** it only reads (no writes to either database)
   and prints no personal data, only counts and table names.

---

### User Story 6 - Anyone can set up, deploy and hand over from written steps (Priority: P3)

The Owner and the server agent have runbooks for: first deploy (create the first Admin with 2FA, grant roles, load the
site's own pages and menus but no demo content), routine deploy and rollback, Google and Facebook sign-in with the
production callback addresses, the YouTube key, email sender setup, and what to check after go-live (search consoles,
share debuggers). The coordination file tells the server agent everything it needs.

**Why this priority**: The server agent works only from written material (Contract rule 9); gaps cost days.

**Independent Test**: The server agent can follow the runbooks without asking a question in the coordination file
(measured in Part B: number of `Questioned` rows about these runbooks).

**Acceptance Scenarios**:

1. **Given** a new production database, **When** the first-deploy runbook is followed, **Then** the site has its home
   page, legal pages, menus and footer, one Admin with 2FA, and no demo courses, demo users or test UPI ID.
2. **Given** the coordination file, **When** this slice's Part A is merged, **Then** requests R5 and R7 are logged as
   delivered with the paths of every file, and new requests for email, the domain and the sign-in keys are open.

---

### Edge Cases

- The tunnel is down but the server is up: the site is unreachable from outside; nothing inside breaks, and the
  server's uptime check reports it (Part B).
- PostgreSQL restarts while the site runs: the API health check reports the database down, pages fail fast with the web
  app's localized error page, and the site recovers on its own when the database returns, without restarting containers.
- Redis loses its data (crash before the append-only file syncs, at most about one second of writes): cached
  sessions may end (users sign in again); periodic work runs again on schedule; a one-off job queued in that second
  (for example one email) can be lost; nothing in the database is lost.
- A deploy's migration fails halfway: the deploy stops before the new images start; the previous images keep running
  against the database backed up just before (rollback runbook says when to restore it).
- A rollback crosses a migration: the runbook says rollback is only safe to tags whose migrations match, and how to
  check.
- The HDD media folder is missing or read-only: the stack refuses to start rather than writing media into a container.
- The search model is missing from a built image: the build fails (it is checked by SHA-256 at build time).
- The disk fills with logs: log rotation caps each service's logs.
- The email provider changes its free limit: only the variables file changes (no code change).
- The gate runs out of memory on a small VM: the summary names the step; the documented minimum VM size is stated.

## Requirements *(mandatory)*

### Functional Requirements

**Deploy gate (US1, request R7)**

- **FR-001**: The repo MUST provide one gate command that runs on a fresh Ubuntu 24.04 machine with only Docker, git
  and the command runner installed, installing any further tools itself at pinned versions.
- **FR-002**: The gate MUST run the same checks as the development CI except speed measurements: API lint and format,
  API types, missing-migration check, API tests (including the real search model test), schema validation, web lint,
  format, types, unit tests, translation completeness, production build, generated-client freshness, and the browser
  tests on the CI stack.
- **FR-003**: The gate MUST use only throwaway services it starts itself, need no secret, never use the database hub,
  clean up after itself, and exit non-zero on any failure with a summary of every step (result and duration).
- **FR-004**: The development CI workflow and the gate MUST NOT drift: a check added to one is added to the other
  (enforced by a test or by sharing the step list).

**Production stack (US2, request R5)**

- **FR-005**: The repo MUST provide a production stack definition with the services named in the Contract (router, web,
  api, worker, video worker, scheduler, upload server, cache/queue, tunnel), the same images as the CI stack, and the
  host's PostgreSQL reached only through the database URL variable.
- **FR-006**: The cache/queue service MUST require a password and keep an append-only file; cache and queue use the
  database numbers in the Contract.
- **FR-007**: Media, video originals and uploads MUST be host folders given by path variables; the stack MUST refuse to
  start when one is missing.
- **FR-008**: Every service MUST have a health check, a restart policy, a memory limit within the documented budget,
  log rotation, and a non-root user; any exception (an image with no shell for a health check, a router binding its
  port) MUST be documented next to the service.
- **FR-009**: The repo MUST provide a variables template listing every production variable with its purpose and where
  its secret comes from, never a value; it MUST cover sign-in keys, the YouTube key, email, the tunnel token, the
  cache password and the path variables.
- **FR-010**: The repo MUST provide recipes to build production images (tagged with the commit and `vYYYY.MM.DD`), start
  them, apply migrations, and roll back to a previous tag without rebuilding. The build recipe MUST refuse to run on a
  machine marked as the development PC.
- **FR-011**: Production settings MUST keep refusing unsafe values at start (existing guard), extended to the new
  variables (email backend, cache password present, allowed hosts set to the real domain, secure cookies).
- **FR-012**: Web and API server processes MUST be tuned for the home server (workers and threads sized for 4 cores /
  8 threads and the RAM budget, with the search model's memory counted).

**Router (US3)**

- **FR-013**: The production router MUST send the security headers in US3 scenario 1 on every response; the content
  security policy MUST allow exactly the sources the site uses (its own origin, the YouTube player, the shell script and
  the framework's bootstrap) and nothing else.
- **FR-014**: The production router MUST answer 404 for the private paths in US3 scenario 3, including `/media/videos/`
  (until the Contract says the server has a public IP).
- **FR-015**: The router MUST serve preview cards as the CI router does, set long cache lifetimes for fingerprinted
  assets and image renditions, and mark API responses not cacheable by shared caches.
- **FR-016**: When the web app or API can't answer, the router MUST serve a static bilingual (en/hi) maintenance page
  with status 503.
- **FR-017**: The production router configuration MUST be tested automatically (headers, refused paths, card route,
  maintenance page) in the development CI and the gate.

**Email (US4)**

- **FR-018**: Production email MUST go through an SMTP provider set only by the email variable, with no new code
  dependency; the provider for v1 is Brevo's free plan (300 emails/day).
- **FR-019**: Production MUST refuse to start with a console, file, in-memory or development mail-catcher email backend,
  or without a sender address on the configured domain.
- **FR-020**: Email sending MUST retry on temporary failure and log permanent failures without exposing the recipient's
  address in logs beyond what is needed to find the job.

**Restore check (US5)**

- **FR-021**: The repo MUST provide a read-only restore check that compares a restored database with the live database
  or a saved count list, covering migrations, the key tables of every app, and readability of published content, and
  exits non-zero with a list of problems on any mismatch.
- **FR-022**: The restore check MUST print only counts, table names and pass/fail, never personal data.

**Runbooks and coordination (US6)**

- **FR-023**: The repo MUST provide runbooks for first deploy, routine deploy and rollback, production sign-in keys,
  email sender setup, and post-go-live checks; `docs/09-ops.md` MUST match the Contract.
- **FR-024**: First deploy MUST be able to load the site's own pages and menus without any demo content (no demo
  courses, users, likes, donations or test UPI ID).
- **FR-025**: When Part A merges, the coordination file MUST record the delivered files for R5 and R7 and open requests
  for production email, the domain and the sign-in keys.

### Key Entities

- **Production variables file:** every setting the live site needs; lives only on the server, mode 600; described by
  the template in this repo.
- **Image tag:** the commit plus a date tag; the unit of deploy and rollback.
- **Restore check report:** per table: source count, restored count, result; plus migration state and content reads.
- **Gate summary:** per step: name, result, duration; plus the overall result.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The gate passes on a clean Ubuntu 24.04 machine on `main`, and each of 4 planted faults (failing test,
  lint error, missing migration, stale client) makes it fail and names the step. Total run time is recorded.
- **SC-002**: The production stack starts from the template with throwaway values and all services are healthy within
  5 minutes of start (images already built); it refuses to start for each of 5 planted unsafe settings.
- **SC-003**: 100% of the private paths answer 404 through the production router, and 100% of sampled responses carry
  the full header set.
- **SC-004**: Zero content-security-policy violations across the main pages and their interactions (home, catalog,
  course, video lesson, answers, donate, search, sign-in, account, admin sign-in), in English and Hindi.
- **SC-005**: Performance budgets still pass with the production router in front: home JS within budget, CLS ≤ 0.1, LCP
  ≤ 2.0 s (CI decides).
- **SC-006**: A sign-up code sent through the production email settings arrives in a real Gmail inbox within 60 seconds
  and not in spam (after the sender domain is set up; before that, with the provider's test sender).
- **SC-007**: The restore check passes on a complete restored copy and fails on each of 3 planted damages (missing rows,
  missing table, older migration state).
- **SC-008 (Part B, server)**: The public URL is served through the tunnel; a restore drill with the app's check
  passes; an outage alert reaches the Owner within 5 minutes of stopping the web service. Logged by the server agent in
  the coordination file.
- **SC-009**: A rollback to the previous tag brings the site back to healthy within 2 minutes.

## Assumptions

- The Contract (home-cloud `docs/07-coordination.md`, version 3) wins over `docs/09-ops.md`; any change to it is a
  request in that file first.
- The domain is not bought yet (O8). Until then the site is reachable only privately (S10), email is tested with the
  provider's test sender, and sign-in callbacks can't be registered. These are tracked as open requests, not blockers
  for Part A.
- Backups, uptime checks, alerts, the tunnel's creation, rate limits at the edge and the gate VM are the server
  agent's work; this slice only supplies what they need from the app.
- Error tracking (GlitchTip) is **not** included in this slice (owner, 2026-11-10): errors go to service logs, and
  the RAM budget favours fewer services. It can be added later without code changes to the web bundle.
- Analytics (Umami) belongs to slice 015.
- Brevo's free plan (300 emails/day, SMTP relay, no card) covers launch volume; a new account may need the provider's
  approval before sending. If its terms change, only the email variable changes.
- The first PC may run the production stack with throwaway values and CI images to test it; images built on it are
  never deployed (D16, D17).
- No new user-facing page except the static maintenance page; no new API endpoint; no new web dependency.
