# Validation Record: Accounts & Auth (Slice 001)

## Summary: success criteria (final, 2026-11-02)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 email sign-up incl. code; social sign-up | < 2 min; < 30 s | Automated: full email lifecycle (sign-up → code → sign-out → sign-in → reset) **6.9 s**; social sign-up **2.2 s**; provider without email (name, email, terms, code) **3.0 s**. A person typing takes longer, but there are no waits beyond email delivery | ✅ |
| SC-002 codes arrive | < 1 min (dev catcher < 10 s) | Mailpit polling in E2E finds every code within the **10 s** helper timeout (typically < 1 s); delivery runs through Celery with retries | ✅ |
| SC-003 staff without 2FA never reach admin | 100%, every entry point | `test_admin_2fa.py`: **29 admin URLs × 5 states = 148 tests** (anonymous, no TOTP, password-only session, non-staff, full access) plus MFA re-auth and setup-then-admin; E2E `staff-2fa.spec.ts` (**1.1 min**, waits for fresh TOTP windows) | ✅ |
| SC-004 no account enumeration | identical responses | `test_enumeration.py` (sign-up, sign-in failure, reset: same status and body) | ✅ |
| SC-005 a11y 100 on account screens; home budgets | no serious/critical axe; JS ≤ 150 KB, CLS ≤ 0.1, LCP ≤ 2.0 s | axe: auth pages (6 × en/hi × light/dark) and signed-in `/me`, `/me/security`, `/me/privacy`, `/me/learning` (en/hi × light/dark) plus the 2FA setup view: **0 serious/critical**. Home JS **153,563 B** on CI (budget 153,600 B: 37 B headroom; local Windows builds split chunks differently and read ~157 KB, so CI is the authority), CLS 0, real-throttling LCP gate passing. Locally, simulated performance on `/hi` dropped to 0.86–0.88 while the dev stack was running and was ≥ 0.9 with it paused (CPU contention, not a regression) | ✅ (JS budget tight) |
| SC-006 export ≤ 1 min; purge ≤ 24 h after grace | | Export ready in **< 6 s** end to end (E2E, Celery worker); purge task daily at 02:30 UTC (beat), tested with `purge_deleted_accounts(now=…)` | ✅ |
| SC-007 social flows | automated with mocks; manual with real apps | Automated ✅ (dummy provider end to end: new user, linking, unverified email, missing email, cancelled/failed, pending-deletion reactivation). **Manual check with the real Google and Facebook apps is pending**: it needs the Maintainer's OAuth keys ([runbook](../../docs/runbooks/social-login-setup.md)) | ⚠️ manual part pending |
| CI run | < 10 min, green | **9 min 28 s**, all 6 jobs green (run 41443841628) | ✅ (tight) |

**Test totals:** API **302** pytest tests (Ruff, mypy strict typing, `makemigrations --check` clean); web **54** Vitest; Playwright **94 passed** on the CI stack (desktop Chromium plus mobile WebKit for the shell).

## Constitution re-check (after implementation)
- **I (API-first):** `/api/v1/me/*` in OpenAPI and the generated client; auth flows use allauth's own OpenAPI document (`auth.json`, typed client). The web never hand-writes request types.
- **II (spec-driven):** spec → plan → tasks → implement → converge (Phase 9, 4 tasks, all done).
- **III (tests first):** every story has API tests and E2E; CI gate.
- **IV (bilingual):** all account pages and emails in en/hi; `check-i18n` identical keys.
- **V (quality and budgets):** AA via axe and token contrast tests; budgets unchanged (account code is in route chunks only; QR encoder loaded on demand).
- **VI (security and privacy):** 2FA for staff, enumeration-safe responses, rate limits, Fernet-encrypted TOTP secrets, append-only audit, DPDP consent/export/deletion, prod guard rejects the dummy provider.
- **VII (reproducible):** CI stack isolated with `-p moc-ci` (see Known issues).
- **VIII (simplicity):** allauth instead of custom auth; one admin policy function.
- **IX (tooling):** `just mail`, `just totp`, `manage.py grant_role`.

**PASS**, with the SC-007 manual step pending keys.

## Quickstart results

### US1–US3
Covered by the automated suites above and re-checked on the dev stack (`/`, `/hi`, `/me`, `/me/security`, `/me/privacy` → 200; `/admin/` anonymous → 302 `/auth/login?next=/admin/`).

### US4: roles & admin 2FA
| Check | Result | Status |
|---|---|---|
| 9 groups after migrate | `test_nine_roles_are_seeded` | ✅ |
| Grant "Content Editor" → `is_staff`, `role_granted` | `test_roles.py`, `test_user_admin.py` | ✅ |
| Staff opens `/admin/` → `/me/security?setup=2fa` | E2E + 29-URL matrix | ✅ |
| TOTP setup → 10 recovery codes once → admin opens | E2E (no second code needed: the setup code counts as MFA for the session) | ✅ |
| Sign out and in → 2FA step before admin | E2E; recovery code works once | ✅ |
| Non-superuser Admin grants Super Admin → rejected | `test_admin_cannot_grant_super_admin` | ✅ |
| AuthEvent admin read-only with IP/UA | `test_audit.py` | ✅ |

### US5: privacy
| Check | Result | Status |
|---|---|---|
| Consent record after sign-up | API tests + `/me/privacy` history (E2E) | ✅ |
| Download my data | E2E: JSON with profile, consents; no password hash or TOTP secret | ✅ |
| Delete (password re-check) → signed out, email +30 d | E2E + API | ✅ |
| Sign in again → reactivated, "cancelled" email | E2E (password) + API (social) | ✅ |
| Purge after grace → user removed, pseudonymised audit | `test_purge_after_grace_…` | ✅ |
| Staff self-delete → 409 | `test_staff_cannot_self_delete` | ✅ |

## Known issues and decisions
- **Email failure edge case:** the spec says sign-up "shows a retryable error" when the email provider is down. The plan sends email asynchronously (Celery with retries), so sign-up never waits on SMTP; the user can resend the code once email is back. Accepted deviation.
- **Deletion cancel happens at the password step** (allauth `pre_login`), before a learner's own 2FA step. Only learners can be pending deletion (staff can't self-delete), so the impact is limited to cancelling a deletion.
- **CI stack isolation (fixed):** the root `.env` sets `COMPOSE_PROJECT_NAME`, which overrode `name: moc-ci`, so `just e2e-ci` recreated and then removed the dev containers. All CI compose calls now pass `-p moc-ci`.
- **Home JS budget headroom is 37 B (CI).** Links from the shell to account routes must use `prefetch={false}` (the first CI run of the convergence work hit 159,103 B because the tab bar prefetched `/me/learning`). Slice 002 must budget any shell change.
- **allauth internals:** the admin policy reads allauth's session authentication records; `test_admin_2fa.py` guards upgrades (ADR-0006).

## CI
Lighthouse now runs as a separate job (one leg per URL) in parallel with Playwright. Before: one E2E job of ~17 min (Lighthouse ~11 min), whole run ~18.5 min.
After: **9 min 28 s** (Playwright job 8 min 10 s including the stack build; Lighthouse legs 6.5 min each, in parallel). The E2E stack build is now the critical path.
