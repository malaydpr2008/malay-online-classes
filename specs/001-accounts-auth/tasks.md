---
description: "Task list for Slice 001 · Accounts & Authentication"
---

# Tasks: Accounts & Authentication (Slice 001)

**Input**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: **included**, written first and confirmed to fail before the code exists (constitution III; spec SC-003, SC-004 and SC-007 need automated proof).

## Format: `[ID] [P?] [Story] Description`
[P] = parallelisable (different files, no unfinished dependency). [USn] = user story from spec.md.

---

## Phase 1: Setup

- [X] T001 Add the API dependencies in `apps/api/pyproject.toml`: `django-allauth[headless,headless-spec,mfa,socialaccount]~=65.21`, `django-auditlog~=3.4`, `pillow`, `cryptography`; dev group: `responses`, `pyotp`. Then `uv lock` and `uv sync`
- [X] T002 [P] Add the `mailpit` service (`axllent/mailpit:v1.33`, UI bound to `127.0.0.1:${MAILPIT_HTTP_PORT:-8025}`, SMTP 1025 internal) to `infra/docker/compose.dev.yml` and `infra/docker/compose.ci.yml`. Add a private `exports` volume to the API services (dev and CI)
- [X] T003 [P] Route `/_allauth/*` to `api:8000` in `infra/docker/caddy/Caddyfile.dev` (keep `/api/v1/internal/*` blocked)
- [X] T004 [P] Add the new keys from [contracts/env.md](contracts/env.md) to `.env.example`, and generate local values in `.env` (Fernet key; `EMAIL_URL=smtp://mailpit:1025`; `ENABLE_DUMMY_SOCIAL=true`)
- [X] T005 [P] Add `just` recipes in `justfile`: `mail` (prints the Mailpit URL), `totp secret` (prints the current TOTP code via `uv run python -c` with `pyotp`)

## Phase 2: Foundational (blocks every story)

- [X] T006 Write settings in `apps/api/config/settings/base.py`:
  - **Apps and middleware:** add allauth apps (`allauth`, `allauth.account`, `allauth.socialaccount`, `.providers.google`, `.providers.facebook`, `allauth.mfa`, `allauth.headless`, `auditlog`); add `allauth.account.middleware.AccountMiddleware`.
  - **Headless:** `HEADLESS_ONLY=True`, `HEADLESS_SERVE_SPECIFICATION=True`, `HEADLESS_FRONTEND_URLS` (web routes from contracts/auth-flows.md).
  - **Account:** `ACCOUNT_LOGIN_METHODS={"email"}`, `ACCOUNT_SIGNUP_FIELDS=["email*","password1*"]`, `ACCOUNT_EMAIL_VERIFICATION="mandatory"`, verification and reset **by code** (15 min, 5 attempts), `ACCOUNT_RATE_LIMITS` (research R10), `ACCOUNT_USER_MODEL_USERNAME_FIELD=None`.
  - **Social:** settings from R4 (dummy provider only if `ENABLE_DUMMY_SOCIAL`).
  - **MFA:** `MFA_SUPPORTED_TYPES=["totp","recovery_codes"]`.
  - **Sessions, email, legal:** `SESSION_ENGINE=cached_db`, `EMAIL_URL` via environ, `DEFAULT_FROM_EMAIL`, `LEGAL_*_VERSION`.
- [X] T007 Wire the URLs in `apps/api/config/urls.py`: `path("_allauth/", include("allauth.headless.urls"))`, `api/v1/me/` (accounts.urls), and `admin/` served by `SecureAdminSite` **in all environments** (no longer DEBUG-only)
- [X] T008 [P] Extend the prod guard in `apps/api/config/settings/guards.py` and `prod.py` (R15): reject a missing `MFA_ENCRYPTION_KEY`, `ENABLE_DUMMY_SOCIAL=true`, and the console or locmem email backends. Write the tests in `apps/api/core/tests/test_prod_checks.py` first
- [X] T009 Write the model tests in `apps/api/accounts/tests/test_models_slice1.py`:
  - ConsentRecord and AuthEvent are append-only (no update or delete through the model API or admin);
  - the `DataExport.expires_at` rule;
  - the `User.deletion_scheduled_for` invariant (requires `is_active=False`).

  Then implement in `apps/api/accounts/models.py`: `avatar`, `deletion_scheduled_for`, and the models `ConsentRecord`, `AuthEvent`, `DataExport` as specified in [data-model.md](data-model.md). Then `just makemigrations accounts`.
- [X] T010 Write the roles tests in `apps/api/accounts/tests/test_roles.py`, covering the invariants in [contracts/roles.md](contracts/roles.md):
  - seeding creates 9 groups and is idempotent;
  - `is_staff` stays in sync on group add, remove and clear;
  - Super Admin ⇔ `is_superuser`;
  - `can_assign` (only a superuser may assign Super Admin);
  - the last superuser can't drop Super Admin.

  Then implement `apps/api/accounts/roles.py`, the `m2m_changed` signal in `signals.py`, and the data migration `0003_seed_roles`.
- [X] T011 [P] Implement the allauth adapters in `apps/api/accounts/adapters.py`:
  - **AccountAdapter:** `send_mail` → Celery `send_email`; language selection; on login, cancel a pending deletion.
  - **SocialAccountAdapter:** minimised `extra_data`; email-verified rules (R4).
  - **MFAAdapter:** Fernet `encrypt`/`decrypt` (R8).

  Unit tests: `apps/api/accounts/tests/test_adapters.py`.
- [X] T012 [P] Implement `apps/api/accounts/tasks.py` `send_email`, using Celery with retry and backoff.
- [X] T013 [P] Add the bilingual email templates listed in [contracts/emails.md](contracts/emails.md): `apps/api/accounts/templates/account/email/*.txt|html` plus Hindi translations in `apps/api/locale/hi/LC_MESSAGES/django.po`. Compile them in the Dockerfile and in CI.
- [X] T014 Extend the client generation in `packages/api-client/scripts/generate.mjs`, `src/index.ts` and the `justfile` `gen-client` recipe:
  - export allauth's spec (`manage.py` command or `GET /_allauth/openapi.json` via the test client) to `auth.yml`;
  - generate `src/auth.d.ts`;
  - add `createAuthClient({ baseUrl, csrfToken })`.

  CI's contract job then checks both specs.
- [X] T015 [P] Implement the web auth plumbing in `apps/web/src/lib/auth.ts`:
  - CSRF handling via `GET /config`;
  - `getSession()`, `signOut()`;
  - `syncLocaleCookie(user)`;
  - `safeNext(path)`, which accepts only same-origin relative paths.

  Unit tests: `apps/web/tests/unit/auth-lib.test.ts`, including open-redirect cases.
- [X] T016 [P] Add the auth UI primitives in `apps/web/src/components/auth/`: `TextField`, `PasswordField` (show/hide, strength hint), `CodeInput` (6 boxes, paste, `autocomplete="one-time-code"`), `ErrorSummary` (`aria-live`), `SubmitButton` (pending state), and `RequireAuth`. Vitest tests in `tests/unit/auth-ui.test.tsx`.
- [X] T017 [P] Add the message namespaces `auth.*`, `me.*`, `legal.*` and `auth.errors.<allauth code>` to `apps/web/messages/en.json` and `hi.json`; `just i18n-check` must pass.

**Checkpoint:** migrations apply, `just ci` is green, `/_allauth/browser/v1/config` returns 200 through Caddy, and Mailpit is up.

---

## Phase 3: User Story 1 — email sign-up and sign-in (P1) 🎯 MVP

**Independent test:** [quickstart.md](quickstart.md) § US1.

### Tests first
- [X] T018 [P] [US1] `apps/api/accounts/tests/test_signup_login.py` covering:
  - sign-up through the headless API (requires full_name and accept_terms);
  - the code email is sent, in the right language;
  - verify by code, with expiry and 5 attempts;
  - login/logout with a case-insensitive email;
  - reset by code, which signs out other sessions;
  - unverified users can only finish verification.
- [X] T019 [P] [US1] `apps/api/accounts/tests/test_enumeration.py`: identical status codes and bodies for existing versus unknown emails on sign-up, failed login and reset request (SC-004).
- [X] T020 [P] [US1] `apps/api/accounts/tests/test_rate_limits.py`: the login, code-resend and reset limits return 429 (FR-007).
- [X] T021 [P] [US1] `apps/web/e2e/auth-email.spec.ts`:
  - full sign-up with the code read via the Mailpit API helper (`e2e/helpers/mailpit.ts`);
  - sign out and sign in;
  - reset;
  - the en and hi flows;
  - axe on each auth page in both themes.

### Implementation
- [X] T022 [US1] `apps/api/accounts/forms.py` SignupForm (full_name, accept_terms); the `account_already_exists` email on duplicate sign-up (adapter).
- [X] T023 [US1] Pages `apps/web/src/app/[locale]/auth/signup/page.tsx`, `verify/page.tsx`, `login/page.tsx` (email/password; 2FA step placeholder until US4), `reset/page.tsx`, `reset/confirm/page.tsx`. Each is a client component with lazy-loaded auth code; `safeNext` redirects.
- [X] T024 [US1] `apps/web/src/components/shell/AccountMenu.tsx`: a client island in the Header with plain `fetch` of the session, fixed-size slot, initials/avatar menu (My account, Sign out), "Sign in" link when anonymous; gzipped under 2 KB. Remove `/auth/login` from `src/config/upcoming-routes.ts`. Vitest tests in `tests/unit/account-menu.test.tsx`.
- [X] T025 [US1] `apps/web/src/app/[locale]/legal/terms/page.tsx` and `legal/privacy/page.tsx`: static, versioned v0.1 drafts in en and hi, linked from the sign-up form and the footer.
- [X] T026 [US1] Budget check: run `just lighthouse` and record home JS, CLS and LCP in `validation.md`. If JS exceeds 150 KB, apply the plan's risk fallback before continuing.

**Checkpoint:** US1 is demoable end to end through the router, with emails in Mailpit.

---

## Phase 4: User Story 2 — Google and Facebook sign-in (P1)

**Independent test:** [quickstart.md](quickstart.md) § US2.

- [X] T027 [P] [US2] `apps/api/accounts/tests/test_social.py` *(done with the real pipeline via the dummy provider, plus adapter unit tests for the Google/Facebook specifics, instead of `responses` mocks)*:
  - new user;
  - auto-link a verified email to an existing account;
  - an unverified provider email is not linked;
  - a missing email goes to the email-signup step;
  - provider error or cancel;
  - a consent record with the right `source` is written.
- [X] T028 [P] [US2] `apps/web/e2e/auth-social.spec.ts`, using the dummy provider: new user, linking to an existing email account, missing email → code; a provider error shows `/auth/error`.
- [X] T029 [US2] `apps/web/src/components/auth/SocialButtons.tsx`: form posts to the provider redirect; shows only the providers enabled in `/config`; buttons follow brand guidance (logo plus text) and use tokens for focus states.
- [X] T030 [US2] `apps/web/src/app/[locale]/auth/callback/page.tsx` (completes the flow, asks for an email when missing) and `auth/error/page.tsx`.
- [X] T031 [US2] Write `docs/runbooks/social-login-setup.md`: step-by-step Google Cloud OAuth client and Meta app setup, redirect URIs, which keys go into `.env`, and how to test.

---

## Phase 5: User Story 3 — profile and settings (P2)

**Independent test:** [quickstart.md](quickstart.md) § US3.

- [X] T032 [P] [US3] `apps/api/accounts/tests/test_profile.py`:
  - `GET/PATCH /api/v1/me/`, matching the [contract](contracts/me-api.openapi.yaml) (phone E.164, language enum);
  - 401 when anonymous;
  - avatar: valid PNG/JPG/WebP stored as 256 px WebP; reject over 2 MB (413), non-images and over 4000 px;
  - DELETE removes the file.
- [X] T033 [P] [US3] Add the `/api/v1/me/` operations to `apps/api/core/tests/test_schema.py` (or `accounts/tests/test_schema.py`), and add `ENUM_NAME_OVERRIDES` entries for the new enums.
- [X] T034 [US3] `apps/api/accounts/serializers.py`, `views.py`, `urls.py`: MeView (GET/PATCH), AvatarView (PUT/DELETE; Pillow verify, centre crop, WebP), with throttles and `extend_schema`. Then `just gen-client`.
- [X] T035 [US3] `apps/web/src/app/[locale]/me/page.tsx`: profile form plus avatar upload with preview. Saving the language syncs `NEXT_LOCALE`.
- [X] T036 [US3] `apps/web/src/app/[locale]/me/security/page.tsx` (part 1): change or set password (set via email code for social-only users); connected accounts list with connect/disconnect, blocking removal of the last method.
- [X] T037 [P] [US3] `apps/web/e2e/me.spec.ts`: profile edit persists; language → Hindi, then `/` redirects to `/hi`; avatar upload and validation errors; `/me` anonymous → login → back; can't disconnect the last method.

---

## Phase 6: User Story 4 — roles and staff security (P2)

**Independent test:** [quickstart.md](quickstart.md) § US4.

- [x] T038 [P] [US4] `apps/api/accounts/tests/test_admin_2fa.py`, parametrised over **every** URL registered on the admin site (SC-003):
  - anonymous → login redirect;
  - staff without TOTP → setup redirect;
  - staff with TOTP but no MFA in the session → reauth;
  - fully authenticated → 200;
  - non-staff → 403.
- [x] T039 [P] [US4] `apps/api/accounts/tests/test_audit.py`:
  - AuthEvent written for staff login success/failure (IP, user agent), MFA enable/fail/reset, role grant/revoke, password change;
  - learner successful logins are not recorded;
  - admin views are read-only.
- [x] T040 [US4] `apps/api/accounts/policy.py` `staff_admin_allowed()` + `admin_site.py` `SecureAdminSite` (login → web sign-in redirect; `has_permission` policy). Register all models on it, and replace the default admin site in `config/urls.py`.
- [x] T041 [US4] `apps/api/accounts/middleware.py` `StaffSessionPolicyMiddleware`: 12 h staff and 30 day learner expiry. Tests in `test_sessions.py`.
- [x] T042 [US4] `apps/api/accounts/admin.py`:
  - User admin with a roles field validated by `can_assign`, and a "reset 2FA" admin action (audited, emails the user);
  - read-only admins for AuthEvent, ConsentRecord and auditlog;
  - auditlog registration for User and groups.
- [x] T043 [US4] `apps/api/accounts/signals.py`: login, failed login, logout and MFA events → AuthEvent (staff scope per data-model.md).
- [x] T044 [US4] `/me/security` (part 2):
  - TOTP setup (QR from the otpauth URL rendered as inline SVG, using a small QR encoder loaded only on this page, plus the secret text);
  - code confirm, recovery codes shown once with download/copy, regenerate, disable (non-staff only);
  - a "required for staff" banner when `?setup=2fa`.

  Also the login 2FA step in `auth/login/page.tsx` (TOTP or recovery code).
- [x] T045 [P] [US4] `apps/web/e2e/staff-2fa.spec.ts`:
  - a seeded staff user opens `/admin/` and is redirected to setup;
  - the test reads the secret and generates the TOTP with `otpauth`/`pyotp` logic in JS;
  - setup, then admin opens;
  - sign out, then sign in with 2FA, then admin;
  - a recovery code works once.

---

## Phase 7: User Story 5 — consent, export and deletion (P3)

**Independent test:** [quickstart.md](quickstart.md) § US5.

- [x] T046 [P] [US5] `apps/api/accounts/tests/test_privacy.py`:
  - consent record on email and social sign-up (versions, IP, source);
  - export lifecycle (queued → ready ≤ 1 min in eager mode; contents exclude secrets; owner-only download; 404 after expiry; 3 per day limit);
  - deletion: reauth required, then deactivated, emailed and scheduled;
  - signing in during the grace period cancels it;
  - purge after 30 days removes the user and anonymises AuthEvent;
  - staff → 409.
- [x] T047 [US5] `apps/api/accounts/signals.py` `user_signed_up` → ConsentRecord (email and social).
- [x] T048 [US5] `views.py` export endpoints and `tasks.py` `build_export` and `purge_expired_exports`; private storage on the `exports` volume.
- [x] T049 [US5] `views.py` deletion endpoint and `tasks.py` `purge_deleted` (daily beat schedule), plus the adapter hook that cancels a pending deletion on login (T011).
- [x] T050 [US5] `apps/web/src/app/[locale]/me/privacy/page.tsx`: consent history, "Download my data" (request → poll → download), and "Delete my account" (explains the 30 days, reauthenticates, confirms).
- [x] T051 [P] [US5] `apps/web/e2e/privacy.spec.ts`: export download contents; deletion → signed out → deletion email in Mailpit → sign in cancels it.

---

## Phase 8: Polish & cross-cutting

- [x] T052 [P] Update `CLAUDE.md` (auth conventions: `createAuthClient`, `RequireAuth`, staff policy reuse for Wagtail) and the `README.md` (Mailpit, social setup runbook link).
- [x] T053 [P] Update `docs/04-roles-permissions.md` with the seeded group names (Reviewer = "Reviewer / Moderator") and the admin 2FA policy; add `docs/adr/0006-admin-2fa-policy.md`.
- [x] T054 CI: Mailpit in `compose.ci.yml` E2E; `ENABLE_DUMMY_SOCIAL=true` only in CI/dev; contract job covers `auth.yml`; confirm the run stays < 10 min (move Lighthouse to one URL per run on PRs if needed).
- [x] T055 Run the full [quickstart.md](quickstart.md); record the results in `specs/001-accounts-auth/validation.md` (SC-001…SC-007, budgets); Constitution re-check; set slice 001 ✅ in `docs/08-slice-roadmap.md`.

---

## Dependencies & order
- **Setup → Foundational → US1** (MVP). US2 needs US1's pages (login/signup host the social buttons). US3 needs US1 (signed-in user). US4 needs US1 (login) and T010/T011 (roles, MFA adapter). US5 needs US1 and US3 (`/me`).
- **Parallel after Foundational:** US2 backend (T027) ∥ US3 backend (T032–T034) ∥ US4 backend (T038–T043) ∥ US5 backend (T046–T049); the web pages follow their story's backend.
- **Budget gate:** T026 must pass before more header or shell changes land.

## Notes
- The real Google and Facebook keys are supplied by the Maintainer (runbook T031). Until then the buttons are hidden, and all automated tests use mocks or the dummy provider.
- The decision about minors (spec Assumptions) has no tasks: there is intentionally no age gate.

## Phase 9: Convergence

- [x] T056 Add a daily beat task that deletes never-verified accounts older than 7 days (no verified email, no social account), with a test, per spec Edge Cases "Unverified account" (missing)
- [x] T057 Make `/me/learning` require sign-in (anonymous → `/auth/login?next=/me/learning`) while it still shows "coming soon", per FR-026 (partial)
- [x] T058 Grant the Admin role `auditlog.view_logentry` (data migration) so Admins can read the model-change audit trail, per FR-018 (partial)
- [x] T059 Add a test that a pending-deletion account signing in through a social provider is reactivated and gets the "deletion cancelled" email, per spec Edge Cases "Signed in elsewhere" (partial)
