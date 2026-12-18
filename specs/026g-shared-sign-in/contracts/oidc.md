# Contract: the sign-in provider at `https://malayonlineclasses.in` (for other sites)

This is what another site (first: the community site, its spec `007-sign-in-through-main-site`) may rely on.
Standard OpenID Connect, authorization-code flow, confidential client.

## Addresses

| Address | Method | Notes |
|---|---|---|
| `/.well-known/openid-configuration` | GET | Discovery. `issuer` = `https://malayonlineclasses.in` |
| `/.well-known/jwks.json` | GET | Public keys (RS256); `Cache-Control: max-age=3600` |
| `/identity/o/authorize` | GET | Start sign-in (parameters below) |
| `/identity/o/api/token` | POST | Code → tokens; `client_secret_basic` or `client_secret_post` |
| `/identity/o/api/userinfo` | GET/POST | Bearer access token → claims |
| `/identity/o/api/revoke` | POST | Revoke a token |
| `/identity/o/logout` | GET | Sign-out (`id_token_hint`, `post_logout_redirect_uri`, `state`, `ui_locales`) |

## Authorize parameters

| Parameter | Required | Meaning |
|---|---|---|
| `client_id`, `redirect_uri` | yes | `redirect_uri` must match a registered address exactly, or the member sees the error page and is **not** redirected |
| `response_type=code`, `scope=openid profile email` | yes | |
| `state`, `nonce` | yes (the site must check them) | |
| `prompt` | no | `none`: answer at once (code, or `error=login_required`); `login`: always ask |
| `ui_locales` | no | `hi` or `en`: the language of every main-site screen in this flow |
| `provider` | no | **Our extension.** `google`: a visitor who isn't signed in goes straight to Google (a moment of "Opening Google…"); ignored for a signed-in member |

## Claims (ID token and userinfo); nothing else is ever sent

| Claim | Value |
|---|---|
| `sub` | The account's permanent number as a string (`"42"`). Store this, never the email |
| `email`, `email_verified` | Only when the primary address is verified (`email_verified` is then `true`) |
| `name` | Full name (may be missing) |
| `picture` | Absolute photo address (missing when there is none) |
| `locale` | `en` or `hi` |

## Lifetimes

ID token 5 min, access token 1 h, code 60 s, no refresh token. The site keeps its own session; to see a block
or deletion it re-runs `prompt=none` (spec 007 chooses when).

## Errors to the site (`redirect_uri?error=…&state=…`)

`login_required` (prompt=none, not signed in) · `access_denied` (an inactive account, or consent refused) ·
`invalid_request` / `unauthorized_client` / `invalid_scope` (the library's).
