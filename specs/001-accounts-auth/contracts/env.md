# Contract: new environment settings (Slice 001)

These are added to `.env.example`. The other keys are unchanged from `specs/000-foundation/contracts/env.md`.

| Key | Required | Example / default | Notes |
|---|---|---|---|
| `MFA_ENCRYPTION_KEY` | ✅ prod (dev default generated) | Fernet key (`python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`) | encrypts TOTP secrets; **losing it disables all staff 2FA** (they must re-enrol). Back it up with the DB secrets |
| `EMAIL_URL` | ✅ | dev: `smtp://mailpit:1025` · prod: provider SMTP URL | parsed by django-environ |
| `DEFAULT_FROM_EMAIL` | | `Malay Online Classes <no-reply@malayonlineclasses.local>` | |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | optional | from Google Cloud console (OAuth client, Web) | button hidden when empty. Redirect URI: `<site>/_allauth/browser/v1/auth/provider/callback/google` (verify the exact path in allauth's config output during setup) |
| `FACEBOOK_APP_ID` / `FACEBOOK_APP_SECRET` | optional | from Meta for Developers | button hidden when empty |
| `ENABLE_DUMMY_SOCIAL` | | `false` (dev/CI tests: `true`) | test-only provider; **rejected by the prod guard** |
| `LEGAL_TERMS_VERSION` / `LEGAL_PRIVACY_VERSION` | | `0.1` | recorded in every consent record |
| `MAILPIT_HTTP_PORT` | | `8025` | dev mail UI, bound to 127.0.0.1 |
