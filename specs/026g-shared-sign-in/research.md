# Research: one shared sign-in (slice 026g)

All facts read from the installed django-allauth **65.21.1** (`apps/api/.venv/.../allauth/`) and this repo on
2026-12-18.

## R1. The provider: allauth's own OpenID Connect provider

- **Decision:** add `allauth.idp.oidc` to `INSTALLED_APPS` and `allauth.idp.urls` at the site root. It serves
  `/.well-known/openid-configuration`, `/.well-known/jwks.json` and `/identity/o/{authorize,logout}` plus
  `/identity/o/api/{token,userinfo,revoke}`. Sites are its `Client` rows (id, name, secret, redirect URIs, scopes,
  `skip_consent`, post-logout URIs). Signing keys come from `IDP_OIDC_PRIVATE_KEYS` (several, with `issued_at`,
  `not_before` and `expires_at`; the newest active one signs, and every active one is published in the JWKS).
- **Rationale:** it's already installed and maintained with the sign-in library we use (constitution VIII). It reads
  the same Django session as the main site's own sign-in, so "already signed in → straight back" (SC-002) comes free.
- **Alternatives:** django-oauth-toolkit (a second auth stack next to allauth, with its own models and admin); a
  separate program such as Keycloak or Authentik (about 1 GB of RAM, a second user store, refused by D26 and
  constitution VII).

## R2. A visitor who isn't signed in

- Fact: `AuthorizationView.get` runs `login_required` **before** it checks the request, and redirects to
  `LOGIN_URL` (`/auth/login`) with `next=/identity/o/authorize?…`. An unknown site would only be refused *after*
  the sign-in.
- **Decision:** a thin subclass, `accounts.oidc.views.SharedAuthorizationView`, mounted on the same path before
  allauth's. For a visitor who isn't signed in it:
  1. finds the `Client` and checks `redirect_uri` exactly against its list; if either is wrong, it answers with the
     plain error page (400) and no redirect (US3-1);
  2. puts the site's id in the session (`oidc_site`) so a new account can record it (R8);
  3. redirects to the web's sign-in page `/{locale}/auth/login?next=<authorize URL>`, shown as the plain screen
     (R11). The locale comes from
     `ui_locales` (OIDC standard; `hi` → `/hi/...`), else the language cookie. With the Google hint (R3) it goes
     to `/{locale}/auth/site/google?next=…` instead.

  A signed-in member gets allauth's own behaviour unchanged (consent skipped for the owner's sites → code → back).
- **Rationale:** this refuses bad requests before anything else (FR-002, SC-004) and keeps allauth's code intact.

## R3. "Continue with Google" on another site goes straight to Google (FR-004)

- Facts: Google sign-in is started by a **POST** (the headless `/_allauth/browser/v1/auth/provider/redirect`, which
  the main site's Google button uses today). A GET start (`SOCIALACCOUNT_LOGIN_ON_GET`) is off, on purpose (login
  CSRF). Under `HEADLESS_ONLY`, the extra steps after Google (2FA for staff, "provider signup" when Google gives
  no email, account linking) all run through the web's headless pages.
- **Decision:** the requesting site adds `provider=google` to the authorize URL. A visitor who isn't signed in is
  sent to `/auth/site/google?next=…`: a web page with no content except "Opening Google…" that at once submits the
  same headless provider POST the main site's own button uses, with `callback_url=/auth/callback?next=<authorize
  URL>`. Google's chooser follows immediately. If the request is wrong, the member sees the plain error page.
- **Rationale:** it reuses the proven path, including staff 2FA (FR-007), joining by verified email (US1-3) and the
  R21 error logging, with no global GET login. The cost is a moment of "Opening Google…" (about 200 ms on a phone)
  with nothing to read or press. The spec's "no main-site page shown" is read as "no screen to read or fill in"
  (spec FR-004 note).
- **Alternatives:** `SOCIALACCOUNT_LOGIN_ON_GET=True` (site-wide login CSRF exposure, and the non-headless flow
  breaks the staff 2FA and provider-signup steps under `HEADLESS_ONLY`); calling the provider's redirect from the
  API (the same headless-stage problem).

## R4. Email with a code and an optional password (Q1, Q4)

- **Decision:** `ACCOUNT_LOGIN_BY_CODE_ENABLED = True`, `ACCOUNT_LOGIN_BY_CODE_TIMEOUT = 15 * 60`,
  `ACCOUNT_LOGIN_BY_CODE_MAX_ATTEMPTS = 5` (the site's limits), and `ACCOUNT_SIGNUP_FIELDS = ["email*",
  "password1"]` (password optional). An account made without a password gets an unusable one and verifies by the
  existing 6-digit code (mandatory verification stays). Headless endpoints: `POST auth/code/request` → pending
  flow `login_by_code` → `POST auth/code/confirm`.
- Enumeration: with `ACCOUNT_PREVENT_ENUMERATION = True` and `ACCOUNT_EMAIL_UNKNOWN_ACCOUNTS = False` (both
  unchanged), a code request for an unknown email gets the same answer and sends nothing. The code page therefore
  says "If an account uses this email, a code is on its way. New here? Create your account" and links to sign-up
  (name, email, terms; no password needed). This keeps US2-1: a new member signs up and confirms the code.
- **Rationale:** these are allauth's built-ins, and the owner chose "everywhere" (Q4).
- Main-site changes (FR-015's only exception): "Email me a code" on `/auth/login`; the password on `/auth/signup`
  becomes optional ("Password (optional)"); the code step lives inside the sign-in form (no new page). Accounts with a password keep using it.

## R5. What a site receives (FR-008)

- Fact: the default `get_claims` gives `sub` = the user's primary key (a `BigAutoField`, never reused by
  PostgreSQL), `email` and `email_verified` for scope `email`, and `name` from `get_full_name()` for `profile`.
- **Decision:** `accounts.oidc.adapter.OIDCAdapter.get_claims` returns exactly: `sub`; `email` +
  `email_verified: true` only when the primary address is verified (otherwise neither); `name`; `picture`
  (the absolute avatar URL, when there is one); `locale` (`en`/`hi`). Nothing else: no roles, staff flag, courses
  or phone. A test pins the key set (SC-004).

## R6. Who can't be signed in (FR-009)

- Facts: Django's `ModelBackend` drops a session whose user `is_active=False` (blocked, or deletion requested: the
  account is inactive during the grace period). allauth refuses unverified addresses at login
  (`ACCOUNT_EMAIL_VERIFICATION = "mandatory"`). `get_user_by_sub` returns `None` for an inactive user, so
  userinfo refuses.
- **Decision:** add a check in `SharedAuthorizationView` for a session user who isn't active (refuse with
  `access_denied`), as a second safety net. In the grace period the member is sent to the sign-in screen, and
  signing in runs `AccountAdapter.pre_login`, which cancels the deletion and sends the existing email (US4-3).

## R7. Signing out (FR-010)

- Fact: `IDP_OIDC_RP_INITIATED_LOGOUT_ASKS_FOR_OP_LOGOUT` (default `True`) shows a form asking whether to sign out of
  the main site too, then redirects to the site's registered `post_logout_redirect_uri`.
- **Decision:** keep the default. Override the templates `idp/oidc/logout.html` and
  `idp/oidc/authorization_form.html` (consent, for any future outside site) as small bilingual Django templates
  (inline token colours, no JavaScript). The language comes from `ui_locales`, else the user's
  `preferred_language`. The redirect after the form is a cross-site form submission, so the production CSP
  `form-action` gets each registered site's origin (`https://community.malayonlineclasses.in`), and the dev Caddy
  gets its local address.

## R8. Logging and consent (FR-013, clarification)

- **Decision:** one console line per outcome from `accounts.oidc` (`oidc site=<client id> user=<pk>
  result=ok|refused reason=<word>`), never codes, tokens, secrets or the email. No database row for learners (the
  slice 001 rule that learner logins aren't recorded stays). Staff sign-ins are already audited (`AuthEvent`).
  A new account made during a flow that started at another site gets `ConsentRecord.via_site` = the site's id,
  read from the session key set in R2.

## R9. Keys, secrets and settings (FR-011)

- **Decision:** one variable, `OIDC_PRIVATE_KEYS`: base64 of a JSON list
  `[{"pem": …, "issued_at": …, "not_before": …, "expires_at": …}]`. Rotation means adding a new entry and
  removing the old one after the token lifetime. `manage.py oidc_key new [--from-env]` prints a new value with a
  freshly generated RSA-2048 key appended. `config.settings.prod` refuses an empty value and the CI test key
  (compared by fingerprint). Dev and CI use a fixed **test-only** key from `config/settings/oidc_test_key.pem`.
  It must be fixed because gunicorn's several workers must publish the same JWKS.
- Sites' secrets: `manage.py oidc_site add|list|show|set-secret|remove` (idempotent; the secret is read from
  stdin so it never appears in shell history, or generated and printed once). The server runs it through
  `sudo hc-apps manage oidc_site …`, and the community site's copy goes into its `secrets.env` (home-cloud).

## R10. Proxy and cache (FR-012)

- **Decision:** add `/.well-known/openid-configuration`, `/.well-known/jwks.json` and `/identity/*` to the `@api`
  matcher in `Caddyfile.prod` and `Caddyfile.dev`. Cloudflare caches only `/_next/static/*` and `/media/images/*`
  (home-cloud `edge.json`), so nothing changes there. Allauth sends `Cache-Control: max-age=3600` on the JWKS, and
  Cloudflare doesn't cache `.json` by default.

## R11. The plain screen for another site (FR-005)

- **Decision (as built):** no new route. The existing `/auth/login`, `/auth/signup`, `/auth/verify` and
  `/auth/callback` pages read `next`; when it is the provider's authorize address, `SiteFlowCard` (a server
  component) titles the card "Sign in to **{site}**" / "with your Malay Online Classes account", adds a link to
  the other language and the terms line, and marks the page `data-plain-screen`. One CSS rule in `globals.css`
  (`body:has(#main [data-plain-screen]) …`) hides everything next to `<main>` (header, footer, tab bar,
  announcement, phone card). It is rendered on the server, so the menus never flash. The site's name comes from
  `GET /api/v1/auth/sites/{client_id}/` → `{id, name, url}` (404 for unknown), read on the server. The hand-off for
  Google is `/auth/site/google` (R3).
- **Rationale:** API first (constitution I); it changes no shell component and adds nothing to any page's JS. The
  member stays on the same pages, and the links between them keep `next`, so the whole flow stays plain.
- **Alternative rejected:** a separate `(plain)` route group. It would still sit inside `LocaleDocument`, which
  draws the shell for every route, and it would duplicate every auth page.

## R12. Tests (constitution III)

- pytest: discovery and JWKS shape; a full authorization-code flow with the test client (authorize → code →
  token → userinfo); an unknown client or redirect refused with no redirect; claims exactly the FR-008 set; an
  inactive user refused; `prompt=none` for a signed-in and a signed-out member; the `provider=google` redirect
  target; the consent skip for owner sites and the consent form for others; the logout form; code login; sign-up
  without a password; `via_site` on consent; prod settings refusing a missing or test key; the `oidc_site` command
  being idempotent.
- Playwright (CI stack): a fake site (a test route that plays the requesting site) runs code sign-in end to end in
  en and hi, and a signed-in member comes back with no input (SC-002). Google itself isn't reachable from CI: the
  hand-off page is checked up to the provider POST (the `dummy` provider in CI, as slice 001's E2E does).
