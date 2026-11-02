# Contract: Authentication flows (allauth headless + web routes)

All auth calls go through `createAuthClient()` from `@moc/api-client`, which is typed from allauth's own OpenAPI document (`packages/api-client/auth.yml`).
- **Web** uses the **browser** client: `/_allauth/browser/v1/...` with the session cookie and the `X-CSRFToken` header (CSRF cookie from `GET .../config`).
- **The future RN app** uses `/_allauth/app/v1/...` with the `X-Session-Token` header.

## Endpoints used (browser client; prefix `/_allauth/browser/v1`)
| Purpose | Method + path | Web route that calls it |
|---|---|---|
| Config (providers enabled, CSRF) | `GET /config` | all auth pages |
| Current session | `GET /auth/session` · `DELETE /auth/session` (sign out) | AccountMenu, RequireAuth |
| Sign up | `POST /auth/signup` `{email, password, full_name, accept_terms}` | `/auth/signup` |
| Verify email by code | `POST /auth/email/verify` `{key: <6-digit code>}` · resend `POST /auth/email/verify/resend` | `/auth/verify` |
| Sign in | `POST /auth/login` `{email, password}` | `/auth/login` |
| 2FA during sign-in | `POST /auth/2fa/authenticate` `{code}` (TOTP or recovery code) | `/auth/login` (step 2) |
| Request password reset code | `POST /auth/password/request` `{email}` | `/auth/reset` |
| Confirm reset by code | `POST /auth/password/reset` `{key, password}` | `/auth/reset/confirm` |
| Social sign-in (redirect) | `POST /auth/provider/redirect` (form post: provider, callback_url=/auth/callback, process=login\|connect) | SocialButtons |
| Social signup (missing email) | `POST /auth/provider/signup` `{email}` | `/auth/callback` |
| Connected accounts | `GET /account/providers` · `DELETE /account/providers` | `/me/security` |
| Change or set password | `POST /account/password/change` | `/me/security` |
| TOTP setup | `GET /account/authenticators/totp` (secret + otpauth URL) · `POST` `{code}` · `DELETE` | `/me/security` |
| Recovery codes | `GET /account/authenticators/recovery-codes` · `POST` (regenerate) | `/me/security` |
| Re-authenticate | `POST /auth/reauthenticate` `{password}` or `POST /auth/code/confirm` (email code, social-only users) | `/me/privacy` (before deletion) |

The exact request and response shapes come from the generated `auth.d.ts`. Field names follow allauth (`key` for codes). The flow state comes from the `meta`/`flows` arrays in allauth's 401 responses.

## Web routes
| Route | Access | Notes |
|---|---|---|
| `/auth/signup` | anonymous (signed-in → redirect `/me`) | name, email, password (with strength hint), terms checkbox (links to `/legal/terms`, `/legal/privacy`), social buttons |
| `/auth/verify` | pending verification | `CodeInput` (6 boxes, `autocomplete="one-time-code"`, paste-friendly), resend with a 60 s countdown |
| `/auth/login` | anonymous | email + password → optional 2FA step; "Forgot password?"; social buttons; `?next=` honoured (same-origin paths only) |
| `/auth/reset` → `/auth/reset/confirm` | anonymous | request code → code + new password |
| `/auth/callback` | provider return | completes the flow; asks for an email if the provider gave none |
| `/auth/error` | any | provider cancelled or failed message, links back |
| `/me` | signed in | profile form, avatar upload |
| `/me/security` | signed in | password, connected accounts, 2FA (required for staff: banner + `?setup=2fa`) |
| `/me/privacy` | signed in | consent history, export (request → poll → download), delete account |
| `/me/learning` | signed in | still "coming soon" (slice 005) |
| `/legal/terms`, `/legal/privacy` | public, static | versioned placeholder texts (v0.1, marked draft) |

`RequireAuth` (client) sends anonymous users to `/auth/login?next=<current path>`. Every redirect target is validated to be a same-origin relative path (no open redirects).

## Error mapping
- **allauth errors** (`errors[].code`, e.g. `invalid_code`, `too_many_login_attempts`, `email_password_mismatch`) map to `auth.errors.<code>` message keys in en/hi, with a generic fallback.
- **Rate limit:** HTTP 429, or 400 with code `too_many_login_attempts` (allauth's login lockout) → `auth.errors.rateLimited`.
- **Password reset request:** answers 401 with a pending `password_reset_by_code` flow (same for unknown emails).
- **Enumeration safety:** these responses are identical, as asserted in the tests:
  - signup with an existing email → the same "check your email" step (the owner gets an "account exists" email);
  - reset for an unknown email → the same success message;
  - login failure → one generic message.

## Session and language
- **After sign-in, or a language change in `/me`:** the client sets `NEXT_LOCALE` to `user.preferred_language` (1 year).
- **Sign-out:** calls `DELETE /auth/session` and resets the account menu. The language cookie is kept.
