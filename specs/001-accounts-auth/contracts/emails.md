# Contract: Transactional emails

Sent by Celery (`accounts.tasks.send_email`) through allauth's adapter. The language is `user.preferred_language`, or the request language at signup. Every template exists in `en` and `hi`, with a plain-text and an HTML part. The From address is `DEFAULT_FROM_EMAIL` (`.env`).

| Template | Trigger | Content |
|---|---|---|
| `email_confirmation_code` | signup, resend | 6-digit code, valid 15 min, "didn't sign up? ignore" |
| `account_already_exists` | signup with a registered email | "someone tried to sign up with your email; sign in or reset your password" |
| `password_reset_code` | reset request (known email) | 6-digit code, valid 15 min |
| `password_changed` | password changed or reset | notice + "wasn't you? reset now" |
| `mfa_enabled` / `mfa_reset` | 2FA turned on / reset by an Admin | notice |
| `deletion_scheduled` | deletion requested | date of deletion, "sign in before then to cancel" |
| `deletion_cancelled` | sign-in during the grace period | notice |

**Dev and CI:** all mail goes to Mailpit (`SMTP mailpit:1025`). UI at `http://127.0.0.1:8025` (dev), API used by E2E.
**Unit tests:** the locmem backend; codes are read from `mail.outbox`.
