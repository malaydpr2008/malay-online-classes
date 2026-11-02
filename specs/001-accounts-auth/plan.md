# Implementation Plan: Accounts & Authentication (Slice 001)

**Branch**: `001-accounts-auth` | **Date**: 2026-11-02 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-accounts-auth/spec.md`

## Summary

This slice adds accounts to the Slice 000 platform:
- **Sign-up and sign-in:** email with 6-digit verification and reset codes, plus Google and Facebook. Built on django-allauth headless, browser client now and app client ready for the RN app.
- **Profile and account settings:** `/me` with avatar, connected accounts, password and 2FA.
- **Roles:** nine seeded role groups, with `is_staff` kept in sync with them.
- **Admin protection:** the Django admin is enforced behind TOTP 2FA and a 12 h idle timeout for staff.
- **Audit:** an append-only log of auth events and role changes.
- **DPDP:** consent records, data export, and account deletion with a 30-day grace period.

All emails go through Celery and are caught by Mailpit in dev and CI. Auth endpoints are typed via allauth's own OpenAPI document in `@moc/api-client`. The signed-in header is a tiny client island, so the home page stays within its budgets.

Decisions: [research.md](research.md) R1–R15.

## Technical Context

**Language/Version**: unchanged from Slice 000 (Python 3.13 / Django 5.2; TypeScript 5 / Next.js 16).

**Primary Dependencies (new)**:
- **API:** `django-allauth[headless,headless-spec,mfa,socialaccount]` ~65.21, `django-auditlog` ~3.4, `Pillow`, `cryptography` (Fernet).
- **Dev and test:** `responses` (mocked OAuth).
- **Infra:** `axllent/mailpit:v1.33` (dev and CI).

**Storage**: new tables in `malay_online_classes_db`:
- **Our models:** `ConsentRecord`, `AuthEvent`, `DataExport`.
- **allauth models:** `account_emailaddress`, `socialaccount_*`, `mfa_authenticator`.
- **auditlog:** `auditlog_logentry`.
- **User additions:** `avatar` and `deletion_scheduled_for` fields.

Sessions use `cached_db` (Redis DB 3 + Postgres). Exports go in a private `exports` volume, not served by Caddy.

**Testing**:
- **pytest:** auth flows through allauth's headless endpoints with the test client; mocked Google/Facebook; the admin 2FA policy across all admin URLs; enumeration parity; rate limits.
- **Vitest:** forms and the account menu.
- **Playwright:** email sign-up via Mailpit codes, sign-in/out, reset, the dummy social provider, profile edit, staff 2FA setup (TOTP generated in the test from the shown secret), and axe on every auth page in both languages and themes.
- **Lighthouse:** both gates unchanged.

**Target Platform / Project Type**: unchanged (monorepo web app plus API).

**Performance Goals**:
- Home JS ≤ 150 KB (account island < 2 KB gzipped), CLS ≤ 0.1, LCP ≤ 2.0 s (real throttling). These are the existing gates.
- Auth API p95 < 300 ms on the dev host, excluding email delivery (asynchronous).

**Constraints**:
- No account enumeration (FR-005).
- Secrets only in `.env`: OAuth keys and `MFA_ENCRYPTION_KEY`.
- The dummy provider never runs in prod (settings guard).
- Public pages stay static (no cookie reads on the server).

**Scale/Scope**: about 12 web routes, 6 DRF endpoints plus the allauth headless surface, 4 models, about 120 i18n keys per language, and 6 email templates × 2 languages.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| # | Principle | How this slice complies | Status |
|---|---|---|---|
| I | API-first, one backend | All auth goes through allauth headless (browser and app clients); profile, export and deletion go through DRF. Both are typed in `@moc/api-client` (allauth spec + spectacular schema); CI drift check covers both | ✅ |
| II | Vertical slices | Spec → plan → tasks; each user story demoable on its own | ✅ |
| III | Test-first | Tests first for: enumeration parity, rate limits, the 2FA admin policy (every admin URL), role/`is_staff` sync, the Super Admin rule, consent records, deletion lifecycle, avatar validation. E2E for US1–US4 | ✅ |
| IV | Bilingual | All pages, errors and emails in en/hi; parity check in CI | ✅ |
| V | Premium, accessible, fast | Token-only UI, axe on all auth pages, island < 2 KB, Lighthouse gates unchanged | ✅ |
| VI | Secure & private | 2FA for staff, encrypted TOTP secrets, append-only audit log, rate limits, no enumeration, DPDP consent/export/erasure, dummy provider blocked in prod | ✅ |
| VII | Self-hosted ops | Mailpit and the exports volume are in compose; no new external services except the OAuth providers, which are the user's choice | ✅ |
| VIII | Simplicity | One auth library (allauth) for local, social, MFA and sessions; no django-otp or JWT stack; auditlog only for model diffs | ✅ |
| IX | Automate repetition | `just gen-client` exports both schemas; `just mail` opens Mailpit; `just totp <secret>` helper for testing 2FA locally | ✅ |

**Gate result:** PASS. Re-check after design: PASS. Complexity note: two OpenAPI documents in one client package (justified in R2).

## Project Structure

### Documentation (this feature)

```text
specs/001-accounts-auth/
├── plan.md · research.md · data-model.md · quickstart.md · tasks.md
├── contracts/
│   ├── me-api.openapi.yaml   # DRF endpoints: profile, avatar, export, deletion
│   ├── auth-flows.md         # allauth headless endpoints used, flows, error mapping, web routes
│   ├── roles.md              # seeded groups, is_staff/superuser rules, admin 2FA policy
│   ├── emails.md             # templates, languages, triggers
│   └── env.md                # new .env keys
└── checklists/requirements.md
```

### Source Code (changes)

```text
apps/api/
├── accounts/
│   ├── models.py            # + avatar, deletion_scheduled_for; ConsentRecord, AuthEvent, DataExport
│   ├── migrations/0002_*    # fields + models; 0003_seed_roles (data migration)
│   ├── adapters.py          # allauth account/social/MFA adapters (async mail, consent, encrypt, deletion cancel)
│   ├── forms.py             # SignupForm (full_name, accept_terms)
│   ├── roles.py             # ROLE names, staff sync, can_assign()
│   ├── signals.py           # user_signed_up → consent; login events → AuthEvent; groups m2m → is_staff
│   ├── admin_site.py        # SecureAdminSite (2FA policy, web login redirect)
│   ├── admin.py             # User admin with roles; read-only AuthEvent/ConsentRecord
│   ├── middleware.py        # StaffSessionPolicyMiddleware
│   ├── serializers.py · views.py · urls.py   # /api/v1/me/...
│   ├── tasks.py             # send_email, build_export, purge_deleted
│   ├── templates/account/email/*  (+ locale/hi)
│   └── tests/               # test_signup_login, test_social, test_admin_2fa, test_roles, test_profile, test_privacy, test_enumeration, test_rate_limits
├── config/settings/base.py  # allauth, headless, mfa, sessions, rate limits, email, auditlog
└── config/urls.py           # /_allauth/, /api/v1/me/, admin via SecureAdminSite
apps/web/src/
├── app/[locale]/auth/{login,signup,verify,reset,reset/confirm,callback,error}/page.tsx
├── app/[locale]/me/{page,security/page,privacy/page}.tsx · app/[locale]/legal/{terms,privacy}/page.tsx
├── components/auth/         # forms, SocialButtons, CodeInput, PasswordField, ErrorSummary, RequireAuth
├── components/shell/AccountMenu.tsx   # header island (plain fetch)
├── lib/auth.ts              # createAuthClient wrapper (CSRF, session), locale cookie sync
└── messages/{en,hi}.json    # auth.*, me.*, legal.*
packages/api-client/         # + auth.yml, src/auth.d.ts, createAuthClient()
infra/docker/                # mailpit service (dev + ci); /_allauth/* route in Caddyfile.dev; exports volume
```

**Structure decision**: extend the existing `accounts` app. No new Django app, since auth, profile and roles are one domain. Web auth UI lives under `components/auth`.

## Risks

| Risk | Mitigation |
|---|---|
| Home JS budget has ~1 KB headroom | AccountMenu uses plain `fetch`; auth code is dynamically imported only on auth pages; CI gate catches regressions. Fallback: move the Footer language links into the server-rendered shell to recover bytes |
| Facebook app review and email permission | The dummy provider covers E2E; real FB is tested manually; the missing-email path is required anyway (US2 scenario 3) |
| allauth headless CSRF and cookies across Next.js + Django | Same origin via Caddy; CSRF token from allauth config endpoint; covered by E2E |
| Celery email delay making tests flaky | Tests poll Mailpit with a timeout (≤ 10 s, SC-002) |
| Wagtail admin (slice 002) bypassing the policy | `SecureAdminSite.has_permission` logic in `accounts.policy.staff_admin_allowed()`, reused by the Wagtail hook in 002 |

## Complexity Tracking

| Item | Why needed | Simpler alternative rejected because |
|---|---|---|
| Second OpenAPI document (allauth) in the client package | Typed auth calls (constitution I) without re-describing allauth's API | Hand-written types drift with allauth upgrades |
