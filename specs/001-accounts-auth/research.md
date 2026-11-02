# Research & Decisions: Accounts & Authentication (Slice 001)

Format: **Decision** · **Rationale** · **Alternatives**. Builds on Slice 000 decisions (`specs/000-foundation/research.md`).

## R1 · Auth library and API shape
- **Decision:** `django-allauth[headless,headless-spec,mfa,socialaccount]` ~65.21, headless only (`HEADLESS_ONLY = True`). Browser client: `/_allauth/browser/v1/...` (session cookie + CSRF). App client: `/_allauth/app/v1/...` (session token), for the future React Native app. Caddy routes `/_allauth/*` to the API container.
- **Rationale:** ADR-0004. One library covers signup, login, email verification **by code** (`ACCOUNT_EMAIL_VERIFICATION_BY_CODE_ENABLED`), password reset **by code** (`ACCOUNT_PASSWORD_RESET_BY_CODE_ENABLED`), social login, connected accounts, TOTP plus recovery codes (`allauth.mfa`), rate limits and session management. FR-006 (web + app on one API) comes for free.
- **Alternatives:** dj-rest-auth + simplejwt (no MFA, no code flows, more glue); hand-written (security risk).

## R2 · Typed client for auth endpoints
- **Decision:** allauth's own OpenAPI document (`HEADLESS_SERVE_SPECIFICATION = True`, `headless-spec` extra) is exported by `just gen-client` to `packages/api-client/auth.yml` and compiled to `src/auth.d.ts`. `@moc/api-client` adds `createAuthClient()` (openapi-fetch, `credentials: "include"`, CSRF header). Our own endpoints (profile, avatar, export, deletion, roles) stay in the DRF/spectacular schema.
- **Rationale:** Constitution I (the web only calls typed clients). Two schemas, one package; the CI contract job checks both for drift.
- **Alternatives:** hand-typed fetch wrappers (drift risk); merging the specs (fragile).

## R3 · Email codes, delivery and testability
- **Decision:**
  - **Codes:** 6 digits (allauth default length), 15 min validity, max 5 attempts; settings: `ACCOUNT_EMAIL_VERIFICATION_BY_CODE_TIMEOUT`, `..._MAX_ATTEMPTS`, `ACCOUNT_PASSWORD_RESET_BY_CODE_*`.
  - **Delivery:** emails are sent asynchronously by a Celery task (allauth adapter `send_mail` → task), so a slow SMTP server never blocks a request.
  - **Templates:** bilingual, via Django i18n (`locale/hi`); the language comes from `user.preferred_language`, or the request language at signup.
  - **Dev and CI:** a **Mailpit** container (`axllent/mailpit:v1.33`) catches all mail. Its web UI is on `127.0.0.1:8025` in dev, and the E2E tests read codes through the Mailpit HTTP API. Unit tests use the locmem backend.
- **Rationale:** SC-002 can be verified, E2E needs real codes, and nothing is ever emailed to real people from dev or CI.

## R4 · Social providers and tests
- **Decision:**
  - **Providers:** `allauth.socialaccount.providers.google` and `.facebook`, configured from `.env` (`GOOGLE_CLIENT_ID/SECRET`, `FACEBOOK_APP_ID/SECRET`). They are enabled only when the keys are present (otherwise the buttons are hidden).
  - **Linking:** `SOCIALACCOUNT_EMAIL_AUTHENTICATION = True` and `SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True`, accepted only when the provider marks the email verified (Google always does; Facebook emails are treated as verified only after our own code check, which covers FR-009).
  - **pytest:** the providers' token and profile endpoints are mocked (`responses`), covering new user, linking, missing email and error cases.
  - **E2E:** allauth's **dummy provider** (`allauth.socialaccount.providers.dummy`), enabled only when `ENABLE_DUMMY_SOCIAL=true` (dev and CI, never prod: the prod settings guard rejects it). It walks the same redirect, callback and linking path in the browser.
- **Rationale:** spec SC-007. The real providers can't run in CI.

## R5 · Sign-up form, consent and name
- **Decision:**
  - **Form:** a custom `ACCOUNT_SIGNUP_FORM_CLASS` adds `full_name` (required) and `accept_terms` (required true).
  - **Consent record:** a `user_signed_up` signal writes `ConsentRecord(purpose="account", terms_version, privacy_version, ip)` for email **and** social signups. Social signups record consent implicitly: the "Continue with Google" button sits under "By continuing you accept the Terms and Privacy notice", which is the standard pattern.
  - **Versions:** the current terms/privacy versions live in settings (`LEGAL_TERMS_VERSION = "0.1"`), so they are bumped when the texts change.
- **Rationale:** FR-020, FR-023.

## R6 · Roles and `is_staff`
- **Decision:**
  - **Seeding:** a data migration `accounts/0002_seed_roles` creates the 9 groups. Model permissions are attached as their apps arrive (each later slice adds its permissions to the groups in its own migration).
  - **Staff flag:** a `m2m_changed` signal on `User.groups` keeps `is_staff` in sync: true if the user holds any group except **Student**, or is a superuser.
  - **Super Admin rule:** granting or revoking **Super Admin** is enforced in the admin form and a model-level check (`accounts.roles.can_assign`): only superusers may do it. The Super Admin group maps to `is_superuser=True`.
  - **Learner** is not a group; it means "any authenticated user".
- **Rationale:** FR-014 and FR-015; Django admin access relies on `is_staff`.

## R7 · 2FA enforcement for the admin area
- **Decision:**
  - **Admin site:** a custom `AdminSite` (`accounts.admin_site.SecureAdminSite`) replaces the default.
    - **Login:** `login()` redirects to the web sign-in `/auth/login?next=/admin/`, so there is one login UI.
    - **Access:** `has_permission()` requires `is_active and is_staff`, an activated TOTP authenticator, and that the session authenticated with MFA (allauth stores the authentication methods in the session).
    - **No 2FA yet:** staff without an authenticator are redirected to `/me/security?setup=2fa&next=/admin/`.
  - **Middleware:** `StaffSessionPolicyMiddleware` sets staff sessions to a 12 h idle expiry (`set_expiry(43200)` on each request) and learners to 30 days.
  - **Coverage:** applies to every `/admin/*` URL. A parametrised test walks all registered admin URLs (SC-003).
  - **Later:** Wagtail's admin (slice 002) will reuse the same `has_permission` policy.
- **Rationale:** FR-016, FR-019, SC-003. Django admin is enabled in production from this slice (admin area for roles), behind 2FA. Slice 000 exposed it only with DEBUG.
- **Alternatives:** django-otp (a second MFA system next to allauth.mfa); a 2FA middleware only (misses the admin-specific login).

## R8 · TOTP secret encryption
- **Decision:** an allauth MFA adapter `encrypt`/`decrypt` using **Fernet** (`cryptography`) with `MFA_ENCRYPTION_KEY` from `.env` (required in prod; the guard checks it). Recovery codes are hashed by allauth already.
- **Rationale:** spec key entities ("stored encrypted"); constitution VI.

## R9 · Audit log
- **Decision:**
  - **Auth events:** `accounts.AuthEvent` (append-only model) records login success and failure, logout, 2FA enabled, reset and failed, password changed, deletion requested, cancelled and completed. It is fed by allauth/Django signals and stores the actor, the target, IP, user agent and outcome.
  - **Model changes:** `django-auditlog` 3.4 records role changes (`User.groups` m2m) and changes to `User`.
  - **Admin:** both are read-only in admin (no add, change or delete permissions, even for superusers).
- **Rationale:** FR-018. auditlog covers model diffs; the auth events need their own table with request metadata.

## R10 · Rate limiting
- **Decision:**
  - **allauth `ACCOUNT_RATE_LIMITS`:** `login_failed: "10/15m/key,30/15m/ip"`, `confirm_email: "1/1m/key"`, `reset_password: "5/15m/ip,3/15m/key"`, `signup: "20/h/ip"`, `reauthenticate: "10/15m/user"`. Backed by the Django cache (Redis DB 3).
  - **Our own endpoints:** DRF throttles on the profile, avatar, export and delete endpoints.
- **Rationale:** FR-007; built in, and tested via allauth's 429 responses.

## R11 · Sessions and language
- **Decision:**
  - **Session storage:** `SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"`.
  - **Cookies:** the session cookie is `SameSite=Lax`, `HttpOnly`, `Secure` in prod. CSRF uses Django's cookie plus the `X-CSRFToken` header from the auth client.
  - **Preferred language:** after sign-in and after a language change in `/me`, the web sets the `NEXT_LOCALE` cookie to `user.preferred_language`, so the existing proxy rule ("/" → remembered language) covers FR-012 with no server lookup.
- **Rationale:** reuses Slice 000's locale mechanism, and pages stay static and cacheable.

## R12 · Signed-in header without hurting the budget
- **Decision:**
  - **Header island:** the header gets `AccountMenu`, a small client island (no new libraries). It calls `GET /_allauth/browser/v1/auth/session` after hydration and renders "Sign in" or the avatar/initials menu.
  - **No layout shift:** it reserves fixed space (CLS 0).
  - **Static pages stay static:** public pages are not made dynamic by reading cookies on the server.
  - **Auth code loads on demand:** the auth client code is dynamically imported only on `/auth/*` and `/me/*` pages. The island uses a plain `fetch` (no client library) to stay small, and its target budget is under 2 KB gzipped.
- **Rationale:** FR-025. Home page JS stays ≤ 150 KB (we're at 152.7 KB of a 153.6 KB limit, so the island must be tiny). It is measured in CI.
- **Alternatives:** server-rendered session state (every page dynamic, no CDN caching); TanStack Query (+13 KB).

## R13 · Profile API, avatar, export, deletion
- **Decision:**
  - **Profile:** DRF `GET/PATCH /api/v1/me/` (full_name, phone, preferred_language, avatar_url, email, has_usable_password, roles, mfa_enabled).
  - **Avatar:** `PUT/DELETE /api/v1/me/avatar/` (multipart). Pillow verifies the image, rejects anything over 2 MB or 4000 × 4000 px, centre-crops it to a square, and stores 256 px WebP at `media/avatars/<uuid>.webp`.
  - **Export:** `POST /api/v1/me/export/` enqueues a Celery task that writes JSON to private storage (not under `/media`). `GET /api/v1/me/export/{id}/` downloads it within 24 h (owner only).
  - **Deletion:** `POST /api/v1/me/deletion/` requires reauthentication (allauth's reauthenticate flow) and sets `is_active=False` and `deletion_scheduled_for = now + 30d`. Signing in again cancels it; the login is allowed for pending-deletion accounts by a custom adapter. A beat task `accounts.purge_deleted` runs daily and anonymises/deletes the user.
  - **Staff:** staff with roles get HTTP 409 with an explanation (FR-022).
- **Rationale:** FR-011, FR-021, FR-022, SC-006.

## R14 · Web pages and components
- **Decision:**
  - **Routes** (`app/[locale]/...`): `auth/login`, `auth/signup`, `auth/verify`, `auth/reset`, `auth/reset/confirm`, `auth/callback` (social return, which allauth redirects to), `auth/error`, `me` (profile), `me/security` (password, connected accounts, 2FA), `me/privacy` (consent history, export, delete), `legal/terms`, `legal/privacy`.
  - **Forms:** client components with native form validation plus server errors mapped to message keys, error summaries with `aria-live`, and correct `autocomplete` attributes (email, current-password, new-password, one-time-code).
  - **Coming soon:** `/auth/login` is removed from `UPCOMING_ROUTES`. `/me/learning` keeps showing coming soon, but behind sign-in.
- **Rationale:** FR-013, FR-024, FR-026.

## R15 · Settings guard additions (prod)
- **Decision:** the prod guard (`config/settings/guards.py`) additionally rejects a missing `MFA_ENCRYPTION_KEY`, `ENABLE_DUMMY_SOCIAL=true`, and the console or locmem email backends.
- **Rationale:** constitution VI; mirrors Slice 000's FR-008 pattern.
