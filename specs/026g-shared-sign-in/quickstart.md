# Quickstart: prove slice 026g

## Dev (the dev VM; `sudo hc-dev start`, `sudo hc-dev hub up`)

1. `just dev-up && just migrate` (adds the provider tables and `ConsentRecord.via_site`).
2. `just oidc-dev-site` registers the fake site `devsite` (idempotent; its secret is the dev-only
   `OIDC_TEST_SITE_SECRET` from `.env.example`, set with `oidc_site add … --secret-stdin`).
3. Open `http://<dev VM>:8080/accounts/test-site/` → "Sign in" → plain screen naming "Dev site" → email code (Mailpit
   `just mail`) → back on the fake site, which shows the claims: exactly `sub, email, email_verified, name,
   locale` (+ `picture` with a photo).
4. Again while signed in on the main site: back in under 3 s with no input (SC-002).
5. `…/accounts/test-site/?provider=google`: "Opening Google…" → the provider page (the `dummy` provider in dev/CI).
6. A changed `redirect_uri` or an unknown `client_id`: error page, no redirect (SC-004).
7. Block the account in `/admin/` → sign in through the fake site: refused (SC-005).
8. `?ui_locales=hi`: every main-site screen in Hindi; sign-out from the fake site asks "also sign out of Malay
   Online Classes?" in Hindi.

## Checks

- `just verify` (pytest, including `accounts/tests/test_oidc_*.py`; web unit and lint; i18n; OpenAPI client).
- `just e2e-ci` runs `e2e/shared-sign-in.spec.ts` (en and hi, code sign-in, return when signed in, refusals,
  sign-out).
- The main site's existing auth E2E specs stay green (FR-015). Only the sign-up password field changes to optional.

## Production (after merge and deploy; server side, home-cloud)

1. `sudo hc-apps manage oidc_key new` → the owner's secrets file gets `OIDC_PRIVATE_KEYS` → `sudo hc-apps env && sudo
   hc-apps up`.
2. `curl -s https://malayonlineclasses.in/.well-known/openid-configuration | jq .issuer` →
   `"https://malayonlineclasses.in"`; `/.well-known/jwks.json` lists one key.
3. `sudo hc-apps manage oidc_site add community --name Community --redirect
   https://community.malayonlineclasses.in/api/v1/auth/oidc/callback/ --logout https://community.malayonlineclasses.in/
   --secret-stdin` (the same secret goes into the community site's `secrets.env`; its spec 007).
4. The owner on a phone (SC-001), once spec 007 is live: Google from the community site in Chrome and in
   WhatsApp's in-app browser.
