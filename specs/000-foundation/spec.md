# Feature Specification: Foundation (Slice 000)

**Feature Branch**: `000-foundation`

**Created**: 2026-11-02

**Status**: Draft

**Input**: User description: "Slice 000 · Foundation — a running development environment with a skeleton website and backend that both talk to the existing database and cache; bilingual (en/hi) branded site shell with light/dark themes and mobile navigation; shared API contract with generated client; automated quality checks on every change; repeatable task commands. Out of scope: real features. Acceptance: one command starts everything, the shell renders in English and Hindi, the backend health check is OK, CI is green." (see `docs/08-slice-roadmap.md` § 000)

## User Scenarios & Testing *(mandatory)*

Actors: the **Maintainer** (the owner/developer working on the project, often through Claude) and
the **Visitor** (anyone opening the website).

### User Story 1 - One-command development environment (Priority: P1)

The Maintainer runs a single command and gets the whole platform running locally: the website,
the backend, the background-job worker and scheduler, the upload service and the internal
router. The backend connects to the **already-running** shared database and cache, and does not
create its own. Code changes appear without a manual restart.

**Why this priority**: every later slice is built and demoed in this environment. Nothing else can be verified without it.

**Independent Test**: on a machine with the prerequisites, clone the repo, copy the example
settings file, fill in the values, run the start command, then open the website and the backend
status page.

**Acceptance Scenarios**:

1. **Given** a fresh clone, a filled-in settings file and reachable shared database and cache, **When** the Maintainer runs the start command, **Then** all services report healthy within 5 minutes on the first run (2 minutes on later runs).
2. **Given** the environment is running, **When** the Maintainer edits a page of the website or a backend file, **Then** the change is visible on refresh within 5 seconds, without restarting anything.
3. **Given** the environment is running, **When** the Maintainer opens the backend status endpoint, **Then** it reports the backend, database, cache and worker as healthy, with the app version.
4. **Given** the shared database is unreachable, **When** the environment starts, **Then** the status endpoint reports the database as unhealthy and names the failing dependency, rather than crashing silently.
5. **Given** the environment is running, **When** the Maintainer runs the stop command, **Then** every service of this project stops, and the shared database and cache containers keep running.

---

### User Story 2 - Branded bilingual site shell (Priority: P2)

A Visitor opens the website and sees a premium, branded shell: header with logo and the main
navigation (Courses, Answers, Institute, Donate), language toggle (English / हिन्दी), theme
toggle (light / dark / system), sign-in placeholder, a footer, and a bottom tab bar on mobile.
The home route shows a placeholder hero built only from the design tokens. Pages that don't exist
yet show a friendly "coming soon" page in the current language.

**Why this priority**: it establishes the design system, i18n and layout that every page depends on, and it is the first thing the owner can show.

**Independent Test**: open `/` and `/hi` on desktop and on a 360 px wide phone; switch language and theme; tab through with the keyboard.

**Acceptance Scenarios**:

1. **Given** a Visitor with no preference, **When** they open the site root, **Then** it renders in English, and opening the Hindi version (`/hi`) renders all shell text in Hindi with correct Devanagari rendering.
2. **Given** a Visitor on any page, **When** they switch language, **Then** they land on the same page in the other language, and the choice is remembered on their next visit.
3. **Given** a Visitor whose device prefers dark mode, **When** they open the site, **Then** it renders in dark mode with no flash of the light theme. Choosing a theme manually is remembered.
4. **Given** a viewport ≤ 768 px, **When** the page loads, **Then** a bottom tab bar (Home, Courses, Answers, My Learning, Menu) is shown and does not cover page content.
5. **Given** a keyboard-only Visitor, **When** they tab through the shell, **Then** every interactive element is reachable, has a visible focus indicator, and a "skip to content" link is offered first.
6. **Given** a nav link whose feature is not built yet, **When** a Visitor follows it, **Then** they see a branded "coming soon" page (not an error), with a link back home.

---

### User Story 3 - Shared API contract and generated client (Priority: P3)

The backend publishes a machine-readable description of its API. A single command regenerates a
typed client package from it, which the website (and later the mobile app) uses to call the
backend. The website's status indicator in the footer (dev only) calls the backend through this
client.

**Why this priority**: the constitution makes the API the single source of truth (Principle I). Setting this up before any feature prevents drift.

**Independent Test**: run the client generation command; verify the generated package changes only when the backend API changes; verify the website reads the backend status through it.

**Acceptance Scenarios**:

1. **Given** the environment is running, **When** the Maintainer runs the generate-client command, **Then** the client package is regenerated from the backend's current API description with no manual edits.
2. **Given** the backend API is unchanged, **When** the client is regenerated, **Then** the result is byte-identical to the committed version.
3. **Given** the website in development mode, **When** a page renders, **Then** the footer shows backend status fetched through the generated client.

---

### User Story 4 - Automated quality gate (Priority: P3)

Every push and pull request runs automated checks: code style and static analysis, backend and
website tests, a website production build, a check that no database changes are missing, and a
check that the committed API client matches the API. Local pre-commit checks catch the same
problems before a commit is made.

**Why this priority**: the constitution requires a green gate to merge (Principle III). Easiest to set up while the codebase is tiny.

**Independent Test**: push a branch with a deliberate style error and see the check fail; fix it and see it pass.

**Acceptance Scenarios**:

1. **Given** a clean branch, **When** it is pushed, **Then** all checks pass in under 10 minutes.
2. **Given** a change that breaks formatting, a test, the build, or leaves the API client stale, **When** it is pushed, **Then** the matching check fails with a message that names the problem.
3. **Given** a Maintainer committing locally, **When** staged files violate formatting or lint rules, **Then** the commit is blocked (or the files are auto-fixed) before it is created.

---

### User Story 5 - Repeatable task commands (Priority: P4)

The Maintainer (or Claude) runs short named commands for everyday tasks: start, stop, logs,
database migrations, demo data, generate client, test, lint, end-to-end tests, and print a
slice brief. Each command works the same way every time and is listed by a help command.

**Why this priority**: Principle IX (automate repetition) — cheaper, consistent work in every later slice.

**Independent Test**: run the help command and each listed command against the running environment.

**Acceptance Scenarios**:

1. **Given** the environment is running, **When** the Maintainer runs the task-list command, **Then** every task is listed with a one-line description.
2. **Given** the environment is running, **When** each task is run, **Then** it completes successfully or fails with a clear message (e.g. "environment not running — run dev-up first").

---

### Edge Cases

- Shared database is reachable but the project database or required extensions are missing → the setup instructions and a one-time bootstrap command create the project database, role and extensions; the status endpoint reports exactly what is missing.
- The settings file is missing or has an empty required value → services refuse to start and name the missing setting (no silent defaults for secrets).
- A port needed by the environment is already in use → the start fails with a message naming the port, and ports are configurable in the settings file.
- An unsupported language code in the URL (e.g. `/fr`) → falls back to the English page (or 404 for an unknown path); never a crash.
- A Hindi translation key is missing → the English text is shown and a warning is logged in development; the build check flags missing keys.
- JavaScript disabled → the shell, navigation and language links still work (theme falls back to system preference).
- Very slow network → the shell's text content is visible before fonts and images finish loading (no invisible text).

## Requirements *(mandatory)*

### Functional Requirements

**Environment**
- **FR-001**: The project MUST provide one command that starts all project services for development and one that stops them, without affecting the shared database and cache.
- **FR-002**: Services MUST connect to the existing shared database and cache over a shared network; the project MUST NOT start its own database or cache in development.
- **FR-003**: The project MUST provide a one-time bootstrap that creates the development database, an application role without superuser rights, and the required database extensions (vector search, trigram, accent-insensitive search).
- **FR-004**: All configuration MUST come from a settings file that is never committed; an example file with every setting documented and no real secrets MUST be committed.
- **FR-005**: Website and backend code changes MUST be picked up automatically while developing.
- **FR-006**: The backend MUST expose a public status endpoint reporting the overall status, per-dependency status (database, cache, worker) and the app version. It MUST return a non-success status code when a dependency is unhealthy.
- **FR-007**: The backend MUST use a custom user account model from the start (email as the login identifier), so later slices never need to migrate it.
- **FR-008**: The backend MUST keep separate configuration for development and production, with production refusing to start in debug mode or with default secrets.
- **FR-009**: The environment MUST include the background worker, the scheduler, the resumable-upload service and the internal router, each running and reporting healthy (no features use them yet).

**Site shell & design system**
- **FR-010**: The website MUST define design tokens (colour, typography, spacing, radius, shadow, motion) for light and dark themes, matching the visual language in `docs/05-information-architecture.md`. Components MUST use tokens only.
- **FR-011**: The website MUST support English (default, no URL prefix) and Hindi (`/hi` prefix). All shell text MUST come from translation files with both languages complete.
- **FR-012**: The website MUST provide header, footer, mobile bottom tab bar, language toggle, theme toggle (light / dark / system, remembered), skip-to-content link, "coming soon" page and a branded not-found page.
- **FR-013**: The website MUST use self-hosted fonts covering Latin and Devanagari, with text visible while fonts load.
- **FR-014**: The shell MUST meet WCAG 2.2 AA for contrast, keyboard access and focus visibility in both themes.
- **FR-015**: The home placeholder MUST meet the performance budget: largest content shown in under 2.0 s on a mid-range phone over 4G, and under 150 KB of first-load script.
- **FR-016**: Every page MUST set the document language (`en` / `hi`) and provide alternate-language links for search engines.

**Contract & quality**
- **FR-017**: The backend MUST publish a versioned machine-readable API description, browsable in development.
- **FR-018**: One command MUST regenerate the typed client package from the API description; the website MUST call the backend only through this package.
- **FR-019**: Automated checks MUST run on every push and pull request: style/lint and static type checks (backend and website), unit tests (backend and website), website production build, missing-database-change check, API-client drift check, and missing-translation check.
- **FR-020**: Local pre-commit checks MUST run formatting and linting on staged files.
- **FR-021**: An end-to-end browser test suite MUST exist with smoke tests covering User Story 2 scenarios 1–4 and the status endpoint.
- **FR-022**: Named task commands MUST exist for: start, stop, logs, migrate, make migrations, seed, generate client, test, lint, end-to-end, slice brief, and a task list.

**Documentation**
- **FR-023**: The README MUST describe prerequisites and getting started in under 10 steps; `CLAUDE.md` MUST be updated with any changed commands or paths.

### Key Entities

- **User account**: the person signing in later (email as login, name, preferred language). Created now only as a model shape — no sign-up or sign-in in this slice.
- **Service status**: the result of the health check — overall state, each dependency's state, app version, timestamp. Not stored.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A Maintainer following only the README gets the full environment running on a prepared machine in under 15 minutes, first try.
- **SC-002**: After the first build, starting the environment takes under 2 minutes, and code edits appear within 5 seconds.
- **SC-003**: The home placeholder scores ≥ 90 in all four automated audit categories (performance, accessibility, best practices, SEO) on mobile, in both languages.
- **SC-004**: 100% of shell text is available in both English and Hindi; the missing-translation check reports zero gaps.
- **SC-005**: The full automated check run finishes in under 10 minutes and passes on the main branch.
- **SC-006**: A deliberately introduced error of each checked kind (style, test, build, stale client, missing database change, missing translation) is caught by the automated checks 100% of the time.
- **SC-007**: The shell is usable at 360 px wide with no horizontal scrolling and all tap targets at least 44 px.

## Assumptions

- The existing shared database already has the vector-search extension available; the project database and role are new and created by the bootstrap.
- The project's cache usage is isolated from other apps on the shared cache (separate logical databases / key prefixes).
- Production deployment, the public tunnel, backups and monitoring are **out of scope** (Slice 014). Only the development environment is delivered here, though settings already separate dev and prod.
- No sign-in, content, CMS or courses in this slice; nav items point to "coming soon" pages.
- Logo: a text wordmark "Malay Online Classes" is used until a final logo is supplied.
- Brand colours are the starting values from `docs/05-information-architecture.md` (ink navy, saffron accent, emerald success); they can be tuned later through tokens only.
- **Where development runs** *(clarified 2026-11-02, revised the same day)*: the home server is not set up yet. Development runs on the **Maintainer's Windows PC** in its container runtime, with the repository at its current location. It uses the PC's existing **central database hub**, which is the shared database and cache. Reload after an edit may take 1–2 s on this PC. The same environment MUST later run unchanged on the home Ubuntu server, which will run the same hub stack. The development site is never exposed to the internet.
- **Shared database hub state** *(2026-11-02)*: at the Maintainer's request, the old hub was backed up and then removed entirely, including its data. A lean hub (database with vector support, plus a password-protected cache, reachable only from this PC) was recreated, and the project's own database and login were created on it.
- **Code hosting & CI** *(clarified 2026-11-02)*: the repository is hosted as a **private GitHub repository**, and automated checks run on GitHub's hosted runners. CI tests use their own temporary database and cache services (with the vector extension), never the Maintainer's hub.

## Clarifications

### Session 2026-11-02
- Q: Where does the development environment run? → A: (revised) On this Windows PC for now, using the existing central database hub, with the repo left where it is. Move it to the home server later without changes.
- Q: What happens to the existing data on the hub? → A: Drop it all, then delete and recreate the hub with pgvector kept. Done after a full backup to `C:\AI\all-in-one-database\backups\2026-11-02-pre-cleanup`.
- Q: Where is the code hosted, and where does CI run? → A: Private GitHub repository with GitHub Actions (hosted runners) on every push and pull request.
