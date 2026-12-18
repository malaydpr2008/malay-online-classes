# Implementation Plan: One shared sign-in for all Malay Online Classes sites

**Branch**: `026g-shared-sign-in` | **Date**: 2026-12-18 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/026g-shared-sign-in/spec.md` (owner's answers Q1 to Q4).

## Summary

The main site becomes an OpenID Connect sign-in provider for the owner's other sites, using the provider shipped
with the installed django-allauth 65.21.1 (`allauth.idp.oidc`). Our own code is a thin layer:

- an authorize view that refuses bad requests before anything else and sends visitors to a plain bilingual screen,
  or straight on to Google with `provider=google`;
- claims limited to the FR-008 facts;
- management commands for sites and keys;
- bilingual sign-out and consent templates;
- a plain web screen;
- the Caddy routes.

The owner's Q4 also turns on sign-in by email code and makes the password optional, site-wide. Research:
[research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 (Django 5.2), TypeScript (Next.js 16)

**Primary Dependencies**: django-allauth 65.21.1 (`idp.oidc`, already installed; it brings `oauthlib` and
`cryptography`, both present). No new package.

**Storage**: PostgreSQL 17. The library's provider tables, plus one new column `ConsentRecord.via_site`.

**Testing**: pytest (API flow with Django's test client), Vitest (plain screen helpers), Playwright on the CI stack
with the fake requesting site `/accounts/test-site/`.

**Target Platform**: the production stack in the apps VM behind the Cloudflare Tunnel; mobile browsers, including
in-app browsers (whole-page redirects only).

**Project Type**: web application (`apps/api` + `apps/web`).

**Performance Goals**: a signed-in member is back on the requesting site in under 3 s (SC-002). The authorize, code
and token steps are each a single fast request.

**Constraints**: no change to the home JS budget (the plain screen is its own route group); FR-015 (main-site sign-in
unchanged apart from Q4); secrets only in env files; enumeration protection kept.

**Scale/Scope**: one requesting site now (community), Story Studio later; a handful of sign-ins a day.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Check | Status |
|---|---|---|
| I. API-first | The site name for the plain screen comes from `GET /api/v1/auth/sites/{id}/` (OpenAPI, generated client); all rules (who may sign in, claims, sites) live in the API | ✅ |
| II. Spec Kit | spec → clarify (Q4) → plan → tasks → analyze → implement | ✅ |
| III. Tests | Every story has pytest flow tests, and US1, US2 and US4 have Playwright too (research R12); provider rules test-first | ✅ |
| IV. Bilingual | Plain screen, code page, hand-off page, sign-out and consent templates and the terms line in en and hi; `ui_locales` drives the language | ✅ |
| V. Fast and accessible | Plain screen = existing auth pages + one CSS rule (no shell change, no new JS); kit components; axe on the new routes (`ui-a11y.spec.ts` routes list) | ✅ |
| VI. Secure and private | Exact redirect addresses, hashed client secrets, keys as secrets, prod refuses a test key, staff 2FA unchanged, FR-008 minimal claims, no codes or tokens in logs, consent recorded with `via_site` | ✅ |
| VII. Self-hosted | No new service; the server registers sites with `hc-apps manage` | ✅ |
| VIII. Simplicity | The library's provider as shipped; our code is subclasses, an adapter, templates and two commands | ✅ |
| IX. Automate | The fake site registers itself; `oidc_site` / `oidc_key` commands | ✅ |

Post-design re-check (after Phase 1): unchanged, all ✅. No Complexity Tracking entries.

## Project Structure

### Documentation (this feature)

```text
specs/026g-shared-sign-in/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md
├── contracts/oidc.md            # what other sites may rely on
├── contracts/api-and-commands.md
├── checklists/requirements.md
└── tasks.md                     # /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/
├── accounts/oidc/               # new package
│   ├── adapter.py               # OIDCAdapter: claims (R5)
│   ├── views.py                 # SharedAuthorizationView (R2, R3, R6), SiteInfoView (API)
│   ├── testsite.py              # /accounts/test-site/ fake requesting site (OIDC_TEST_SITE only)
│   ├── sites.py                 # validation for addresses, helpers shared by command and views
│   └── log.py                   # one console line per outcome (R8)
├── accounts/management/commands/oidc_site.py, oidc_key.py
├── accounts/templates/idp/oidc/logout.html, authorization_form.html, error.html
├── accounts/models.py           # ConsentRecord.via_site (+ migration)
├── accounts/signals.py          # on_signed_up reads session oidc_site
├── accounts/tests/test_oidc_*.py
├── config/settings/base.py      # INSTALLED_APPS, IDP_OIDC_*, ACCOUNT_LOGIN_BY_CODE_*, SIGNUP_FIELDS
├── config/settings/prod.py      # refuse missing/test key, OIDC_TEST_SITE
├── config/settings/oidc_test_key.pem   # TEST ONLY (dev/CI)
└── config/urls.py               # our authorize view first, then allauth.idp.urls; sites endpoint
apps/web/
├── src/app/[locale]/(site)/auth/{login,signup,verify,callback}/page.tsx (SiteFlowCard), auth/site/google/page.tsx
├── src/components/auth/SiteFlowCard.tsx, ProviderHandoff.tsx; src/styles/globals.css (the plain rule)
├── src/components/auth/forms.tsx (code request + confirm, optional password), site.tsx (plain screen pieces)
├── src/lib/auth.ts (requestLoginCode, confirmLoginCode), src/lib/sites.ts (getSite)
├── messages/en.json, hi.json    # auth.site.*, auth.code.*, legal line
└── e2e/shared-sign-in.spec.ts
infra/docker/caddy/Caddyfile.prod, Caddyfile.dev   # routes + form-action
infra/docker/.env.prod.example, compose.ci.yml, .env.example   # OIDC_PRIVATE_KEYS, OIDC_TEST_SITE(_SECRET)
CMS legal pages (seed_cms / setup_site): the terms and privacy line (FR-014)
docs/04-roles-permissions.md, docs/09-ops.md, CLAUDE.md (a short "Shared sign-in" section)
```

**Structure Decision**: the existing web application layout. The provider code is a sub-package of `accounts`
(it belongs to accounts and sign-in), and the plain screen is a separate route group so it adds nothing to the site
shell.

## Phases (for /speckit-tasks)

1. **Setup**: settings, URLs, Caddy, env examples, the test key, migration.
2. **Foundational**: `oidc_site`/`oidc_key` commands, the adapter (claims), `SharedAuthorizationView` (checks,
   session key, redirects), sites endpoint + client generation, fake test site, logging.
3. **US3 (allowed sites)** first, because every other story needs it: refusals, consent skip, secret change.
4. **US2 (email)**: code login and optional password on the main site; plain screen with email; code page.
5. **US1 (Google)**: hand-off page; return when signed in; joining by email; staff 2FA.
6. **US4 (block, delete, sign out)**: inactive refusal, grace-period cancel, bilingual sign-out.
7. **Polish**: terms line (FR-014), docs, CLAUDE.md section, a11y routes, `validation.md`, home-cloud request (server:
   key, site registration, Caddy CSP is in this repo).

## Complexity Tracking

None.
