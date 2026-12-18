# Contract: our own API, web routes, settings and commands (slice 026g)

## API (OpenAPI, generated client)

`GET /api/v1/auth/sites/{client_id}/`: public, throttled like other anonymous reads.

- 200 `{"id": "community", "name": "Community", "url": "https://community.malayonlineclasses.in"}` (`url` = the
  origin of the first registered redirect address).
- 404 for an unknown id. Nothing else about the site (no secret, no addresses).

## Web routes (`apps/web`)

| Route | What |
|---|---|
| `/{locale}/auth/site?next=<authorize URL>` | Plain screen: the site's name, Google, "Continue with email" (password or code), "New here? Create your account" (`&mode=signup`) |
| `/{locale}/auth/site/google?next=<authorize URL>` | Hand-off: "Opening Google…" and the headless provider POST with `callback_url=/auth/callback?next=<authorize URL>` |
| `/{locale}/auth/code` | Enter the 6-digit code (main site; also used inside the plain screen) |
| `/{locale}/auth/login` | Adds "Email me a code" |
| `/{locale}/auth/signup` | The password becomes optional |

`next` passes `safeNext` (same-origin path) and must start with `/identity/o/authorize` on the plain screens;
otherwise they show the main site's normal sign-in.

## Settings and variables

| Name | Where | Value |
|---|---|---|
| `OIDC_PRIVATE_KEYS` | `.env` / prod env (**secret**) | base64 JSON list of keys (research R9); prod refuses empty or the test key |
| `IDP_OIDC_*` | `config/settings/base.py` | `PRIVATE_KEYS` from the variable; `ADAPTER = "accounts.oidc.adapter.OIDCAdapter"`; `RATE_LIMITS` kept at the library's defaults |
| `ACCOUNT_LOGIN_BY_CODE_*`, `ACCOUNT_SIGNUP_FIELDS` | base.py | research R4 |
| `OIDC_TEST_SITE` | dev/CI only | `True` turns on `/accounts/test-site/` (the fake requesting site for tests); prod refuses it |

## Management commands (run in production with `sudo hc-apps manage …`)

- `oidc_key new [--from-env]`: prints a new `OIDC_PRIVATE_KEYS` value (the existing keys plus a new RSA-2048
  key, issued now). Never writes a file.
- `oidc_site add <id> --name <name> --redirect <url> [--redirect …] --logout <url> [--outside]`: creates or
  updates (idempotent). The secret is read from stdin (`--secret-stdin`) or generated and printed once. Owner
  sites skip consent; `--outside` asks for it.
- `oidc_site list` · `oidc_site show <id>` (never the secret) · `oidc_site set-secret <id> --secret-stdin` ·
  `oidc_site remove <id>`.

## Proxy

`Caddyfile.prod` / `.dev`: the `@api` matcher also covers `/.well-known/openid-configuration`,
`/.well-known/jwks.json` and `/identity/*`. Production CSP `form-action` adds
`https://community.malayonlineclasses.in`.
