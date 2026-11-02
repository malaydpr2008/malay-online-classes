# Data Model: Accounts & Authentication (Slice 001)

## User (`accounts.User`), extended
Existing fields from Slice 000 stay. New:

| Field | Type | Rules |
|---|---|---|
| `avatar` | image (path) | optional; stored as 256 × 256 WebP under `avatars/<uuid>.webp`; source must be JPG/PNG/WebP, ≤ 2 MB, ≤ 4000 × 4000 px |
| `deletion_scheduled_for` | datetime, nullable | set on a deletion request to now + 30 days; cleared when cancelled. Requires `is_active=False` while set |

**Derived:**
- **email verified:** from allauth `EmailAddress(verified=True, primary=True)`.
- **mfa enabled:** from an allauth `Authenticator(type=TOTP)` existing.
- **roles:** `groups`.

**State transitions:**

```
active ──request deletion──▶ pending_deletion (is_active=False, deletion_scheduled_for=T+30d)
pending_deletion ──sign in (any method) before T──▶ active (deletion cleared, AuthEvent "deletion_cancelled")
pending_deletion ──purge job after T──▶ purged (row deleted; AuthEvent keeps an anonymised actor id)
```

## ConsentRecord (`accounts.ConsentRecord`), append-only

| Field | Type | Rules |
|---|---|---|
| `user` | FK User | on delete: CASCADE (consent is personal data, purged with the user) |
| `purpose` | choice | `account` (this slice); later `newsletter`, `guardian` … |
| `terms_version` | char 16 | from `settings.LEGAL_TERMS_VERSION` |
| `privacy_version` | char 16 | from `settings.LEGAL_PRIVACY_VERSION` |
| `granted_at` | datetime | default now |
| `ip_address` | GenericIPAddress, nullable | from the request (`X-Forwarded-For` trusted only from Caddy) |
| `source` | choice | `email_signup` · `google` · `facebook` · `dummy` |

No update or delete through the app or admin.

## AuthEvent (`accounts.AuthEvent`), append-only audit

| Field | Type | Rules |
|---|---|---|
| `event` | choice | `login_succeeded`, `login_failed`, `logout`, `mfa_enabled`, `mfa_failed`, `mfa_reset_by_admin`, `password_changed`, `password_reset`, `deletion_requested`, `deletion_cancelled`, `deletion_completed`, `role_granted`, `role_revoked` |
| `actor` | FK User, nullable, SET_NULL | who did it (null for failed logins of unknown emails) |
| `target` | FK User, nullable, SET_NULL | whom it affected (role changes, admin resets) |
| `actor_label` | char 254 | email at the time; for `deletion_completed`, replaced by `deleted-user-<id>` |
| `detail` | JSON | e.g. `{"role": "Content Editor"}`, `{"method": "google"}` |
| `ip_address`, `user_agent` | GenericIP / char 512 | from the request |
| `created_at` | datetime | indexed |

**Scope:** all staff events are recorded, plus learner login failures, password, MFA and deletion events. Successful learner logins are not recorded (privacy and volume).

## DataExport (`accounts.DataExport`)

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | public identifier |
| `user` | FK User, CASCADE | |
| `status` | choice | `pending` → `ready` / `failed` |
| `file` | file (private storage, `exports/`) | JSON; not under `/media` |
| `created_at` · `expires_at` | datetime | expires_at = ready_at + 24 h; a beat job deletes expired files |

**Export content:** profile, email addresses, social accounts (provider + uid + email only), consent records, roles, MFA enabled flag (no secrets), account dates.

## Third-party tables (allauth, auditlog)
- `account_emailaddress`: email, verified, primary.
- `socialaccount_socialaccount`: provider, uid, extra_data (minimised: name, email, picture URL only).
- `mfa_authenticator`: TOTP secret (encrypted via the MFA adapter, R8), recovery codes (hashed).
- `auditlog_logentry`: User field and group changes.

## Roles (Django `Group`)
Seeded by a data migration (see [contracts/roles.md](contracts/roles.md)): `Super Admin`, `Admin`, `Content Editor`, `Reviewer`, `Instructor`, `Front Desk`, `Accountant`, `Teacher`, `Student`.
