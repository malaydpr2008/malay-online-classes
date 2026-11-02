# ADR-0006 · One sign-in and a session-level 2FA policy for the admin
- **Status:** Accepted · 2026-11-02

## Context
Staff use the Django admin now and the Wagtail admin from slice 002. Both have their own login pages,
which would mean a second sign-in UI without our 2FA step, rate limits, translations or audit trail.
The constitution requires 2FA for every staff account.

## Decision
- The admin has **no login form**. `SecureAdminSite` sends every request through one policy function,
  `accounts.policy.staff_admin_allowed(request)`: signed in → active staff → TOTP enrolled → a 2FA code
  used in this session (allauth's authentication records). Each failure redirects to the matching web
  page (`/auth/login`, `/me/security?setup=2fa`, `/auth/login?reauth=mfa`) or answers 403.
- Confirming the first TOTP code during setup counts as using 2FA in the session, so staff go straight
  from setup to the admin.
- Staff can't delete their own TOTP. The headless delete endpoint is overridden because allauth's
  adapter hook isn't consulted there. Admins reset 2FA with an audited admin action.
- Staff sessions idle out after 12 h (`StaffSessionPolicyMiddleware`).
- Slice 002 wraps the Wagtail admin with the same function instead of adding another check.

## Consequences
+ One sign-in experience (bilingual, rate-limited, audited) for learners and staff.
+ The policy is one tested function (`test_admin_2fa.py` walks every admin URL).
− Staff who sign in with a password only must confirm a code before the admin opens. That is intended.
− The policy relies on allauth's session authentication records, which are internal API. An allauth
  upgrade must keep `test_admin_2fa.py` green.
