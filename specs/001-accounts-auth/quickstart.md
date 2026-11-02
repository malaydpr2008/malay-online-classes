# Quickstart & Validation: Accounts & Authentication (Slice 001)

Run on the dev PC with the stack up (`just dev-up`). The mail UI is at http://127.0.0.1:8025 (Mailpit).
Automated coverage: `just ci` (pytest + Vitest) and `just e2e` / `just e2e-ci` (Playwright with Mailpit and the dummy provider).

## US1: email sign-up / sign-in
| Check | Expected |
|---|---|
| `/auth/signup` → name, new email, password, accept terms | "Check your email"; code in Mailpit within 10 s (en or hi template by page language) |
| Enter the code | Signed in; header shows initials menu; redirected back |
| Wrong code ×5 | Error each time; the code is then invalid; "resend" works after 60 s |
| Sign out → sign in with an UPPERCASE email | Works (case-insensitive) |
| `/auth/reset` with known and unknown emails | Identical success message; only the known one receives a code |
| Sign up again with a registered email | Same "check your email" step; the owner receives an "account exists" email |
| 11 bad passwords for one email | 429 → "Too many attempts, try again later" |

## US2: social
| Check | Expected |
|---|---|
| Dev with `ENABLE_DUMMY_SOCIAL=true`: "Continue with Dummy" (new email) | Account created, consent recorded (`source=dummy`) |
| Dummy with an email that already has an account | Linked (one user, two sign-in methods in `/me/security`) |
| Dummy without an email | Asked for an email → code → account |
| Real Google / Facebook (when keys are set) | Same as above, manually |

## US3: profile
| Check | Expected |
|---|---|
| `/me`: edit name, phone (`+919876543210`), language → Hindi | Saved; open `/` → redirected to `/hi` |
| Upload a 1 MB PNG avatar; then a 3 MB file; then a `.txt` | Square avatar in header; 3 MB → "max 2 MB"; txt → "not an image" |
| `/me/security`: disconnect the only sign-in method | Blocked with explanation |
| Open `/me` signed out | → `/auth/login?next=/me` → back to `/me` after sign-in |

## US4: roles & admin 2FA
| Check | Expected |
|---|---|
| `just migrate` on a fresh DB | 9 groups exist |
| Admin gives user X "Content Editor" | X `is_staff=true`; AuthEvent `role_granted` |
| X opens `/admin/` | → `/me/security?setup=2fa` (no admin data visible) |
| X sets up TOTP (`just totp <secret>` prints the current code) | 10 recovery codes shown once; `/admin/` now opens |
| X signs out and back in | 2FA step required before `/admin/` |
| Non-superuser Admin tries to grant "Super Admin" | Rejected with an error |
| AuthEvent list in admin | Shows logins/failures with IP and user agent; no add/change/delete buttons |

## US5: privacy
| Check | Expected |
|---|---|
| After sign-up: admin → Consent records | One record with versions 0.1/0.1, IP, source |
| `/me/privacy` → Download my data | Ready ≤ 1 min; JSON contains profile, providers (no tokens), consents, roles |
| Delete account (re-enter password) | Signed out; Mailpit: "deletion scheduled" with date +30 d |
| Sign in again | Reactivated; "deletion cancelled" email |
| Request again; run `just shell` → `accounts.privacy.purge_deleted_accounts(now=timezone.now() + timedelta(days=31))` (beat runs `accounts.purge_deleted_accounts` daily at 02:30 UTC) | User removed; AuthEvent `deletion_completed` with an anonymised label |
| Staff with roles → delete | 409 "remove your roles first" |

## Budgets and quality
| Check | Expected |
|---|---|
| `just lighthouse` / CI | Home JS ≤ 150 KB (AccountMenu island counted), CLS ≤ 0.1, LCP ≤ 2.0 s |
| Playwright axe on all auth/me pages (en/hi, light/dark) | No serious or critical violations |
| `just gen-client` twice | No diff in `schema.yml`, `auth.json`, `*.d.ts` |
