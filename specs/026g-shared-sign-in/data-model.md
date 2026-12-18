# Data model: one shared sign-in (slice 026g)

There are no new tables of our own. The provider's tables come with `allauth.idp.oidc`, and its migrations run with
`just migrate`.

## Allowed site: `allauth.idp.oidc.models.Client` (the library's)

| Field | Our use |
|---|---|
| `id` | The site's short id, chosen by the owner: `community`. It's the `client_id` the site sends |
| `name` | Shown on the plain screen and in the consent form: "Community" (hi: the same name; it's a proper name) |
| `secret` | Stored hashed by the library; set by `oidc_site add` / `set-secret` (stdin), never shown again |
| `type` | `confidential` (the site's server holds the secret) |
| `scopes` | `openid profile email` |
| `grant_types` / `response_types` | `authorization_code` (+ `refresh_token` not granted) / `code` |
| `redirect_uris` | Exact addresses, one per line: `https://community.malayonlineclasses.in/api/v1/auth/oidc/callback/`; in dev and CI the local address |
| `post_logout_redirect_uris` | Exact: `https://community.malayonlineclasses.in/` |
| `skip_consent` | `True` for the owner's own sites (FR-003); `False` is the default for anything else |

Validation: exact addresses, no wildcards; `https://` required in production, `http://` allowed only outside
production (`oidc_site` and `accounts.oidc.sites`). The id is a slug.

## Shared account: `accounts.User` (unchanged)

- `sub` = `str(user.pk)` (BigAutoField, never reused).
- Claims (R5): `email`/`email_verified` (primary, only when verified), `name` (`get_full_name()`), `picture`
  (absolute avatar URL or omitted), `locale` (`preferred_language`).
- Password may now be unusable (sign-up without a password, Q4). Code sign-in and Google still work, and "Set a
  password" in the account's security page already handles an unusable password (`changePassword` without the
  current one).

## Consent: `accounts.ConsentRecord` (one new field)

| Field | Type | Rule |
|---|---|---|
| `via_site` | `CharField(max_length=100, blank=True, default="")` | The `Client.id` whose flow made the account (session key `oidc_site`, R2); empty for sign-ups on the main site |

Append-only, as before. One migration; no data migration.

## Signing keys (settings, not tables)

`OIDC_PRIVATE_KEYS` (base64 JSON list) → `IDP_OIDC_PRIVATE_KEYS`. Each entry has `pem`, `issued_at`, optional
`not_before` and `expires_at`. The newest active key signs; every active key is published.

## Session keys (no table)

| Key | Set by | Read by | Cleared |
|---|---|---|---|
| `oidc_site` | `SharedAuthorizationView` (anonymous visitor) | `on_signed_up` (consent `via_site`) | after sign-up, or replaced by the next flow |
