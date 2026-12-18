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

## CI (PR #63, `full-ci`)

- Lighthouse: every leg passed (home JS budget, CLS and LCP unchanged by the slice).
- API: 3,182 tests pass on GitHub's runner. The one first failure was the URL-walk guard: `auth-site` is now in
  `NOT_CONTENT` (a site's name, not content).
- E2E, fixed on the way:
  - `cms-pages.spec.ts` expected legal version 1.0; the slice raises it to 1.1.
  - In CI the browser opens `127.0.0.1:18080` while `SITE_URL` is `localhost:8080`. The fake site now registers and
    uses the address the browser used.
  - The fake site now forgets its own sign-in before asking the provider, as a real site does. Before, "stay
    signed in" still showed the member there.
  - The wrong-code step waits for the first code email: emails leave through a queue, so a late first email was
    read as the second code.
- Final PR run: all green. Merged 2026-12-18; the push run on `main` passed and the server deployed it.

## Before merging

Production refuses to start without `OIDC_PRIVATE_KEYS`. home-cloud R34 (PR #63 there, merged) makes
`infra/apps/apply.sh` create the key. It must run on the server (`sudo infra/apps/apply.sh`, then
`sudo hc-apps env`) **before** this PR merges, or the next deploy fails its health check and rolls back.

Done: `apply.sh` made the key on 2026-12-18 before the merge.

## Live (2026-12-18)

| Check | Result |
|---|---|
| `https://malayonlineclasses.in/.well-known/openid-configuration` | 200, issuer `https://malayonlineclasses.in` |
| `/.well-known/jwks.json` | 1 key (the production key, not the test key: production refuses that) |
| Unknown site at `/identity/o/authorize` | 400, no redirect |
| `/accounts/test-site/` | 404 (the fake site is off in production) |
