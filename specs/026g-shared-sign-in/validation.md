# Validation · 026g shared sign-in

Date: 2026-12-18. Branch `026g-shared-sign-in`, PR #63. Server request: home-cloud R34 (PR #63 there).

## Quickstart, dev part (T038; dev VM 10.30.0.2)

| Check | Result |
|---|---|
| `/.well-known/openid-configuration` | issuer `http://10.30.0.2:8080` (= `SITE_URL`), authorize `/identity/o/authorize`, scopes `openid profile email` |
| `/.well-known/jwks.json` | 1 RSA key (the dev test key) |
| Unknown `client_id` with a foreign `redirect_uri` | **400**, no `Location` (no redirect) |
| `devsite` with an unregistered `redirect_uri` | **400**, no redirect |
| Test site `start/?ui_locales=hi` → authorize, signed out | 302 to `/hi/auth/login?next=/identity/o/authorize?…` (the plain screen, Hindi) |
| `GET /api/v1/auth/sites/devsite/` · `/stranger/` | 200 · 404 |
| Plain screen (seen earlier today) | "Dev site में साइन इन करें", the terms line, `data-plain-screen`, the "English" switch; no header or footer |

## Checks (T037)

| Check | Result |
|---|---|
| New API tests (7 files, `accounts/tests/test_oidc_*.py`, `test_login_by_code.py`) | 57 passed (dev VM) |
| Ruff, ruff format, mypy (798 files) | clean |
| Web: tsc, ESLint, Prettier, Vitest | clean; 904 unit tests passed (incl. `safeNext` keeps an authorize address, T029) |
| `just gen-client` | regenerated (`/auth/code/request`, `/api/v1/auth/sites/{client_id}/`); spectacular `--fail-on-warn` passed |
| Full API suite, E2E (`shared-sign-in.spec.ts` and the rest), Lighthouse | GitHub CI on PR #63 (`full-ci`): see § CI |

### Success criteria

| SC | How it is shown |
|---|---|
| SC-001 Google with one choice, phone browsers | **Open (T039):** checked on the owner's phone (Chrome and WhatsApp's in-app browser) once community spec 007 is live; carried there as an open item. The hand-off is covered by E2E with the dummy provider |
| SC-002 already signed in → in at once | `test_oidc_flow.py` (code issued with no page); E2E `#check` (`prompt=none`) returns the claims |
| SC-003 same account number everywhere | `test_oidc_claims.py` (`sub` = the user id for Google and email sign-ins); E2E checks the claim set is only `sub, email, email_verified, name, picture, locale` |
| SC-004 strangers refused | `test_oidc_sites.py` (unknown site, unregistered and look-alike addresses, http in production); dev probes above; E2E unknown site → 400 |
| SC-005 blocked accounts; old suite unchanged | `test_oidc_accounts.py` (inactive → `access_denied`, no code); existing auth tests and E2E changed only where the password was required (it is now optional) |

## CI

(filled in when the PR's run finishes)
