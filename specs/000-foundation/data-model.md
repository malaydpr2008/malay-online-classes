# Data Model: Foundation (Slice 000)

## User (`accounts.User`), persisted
The custom auth model exists from the first migration (`AUTH_USER_MODEL = "accounts.User"`). This slice has
no sign-up or sign-in flows; slice 001 adds them.

| Field | Type | Rules |
|---|---|---|
| `id` | big auto PK | |
| `email` | email, max 254 | **unique, case-insensitive** (normalised to lower case on save; unique index on `Lower(email)`); `USERNAME_FIELD` |
| `full_name` | char 150 | optional (blank allowed) |
| `phone` | char 20 | optional; E.164 format validated when present (`^\+[1-9]\d{7,14}$`) |
| `preferred_language` | char 2, choices `en` · `hi` | default `en` |
| `is_active` | bool | default `True` |
| `is_staff` | bool | default `False` |
| `is_superuser`, `groups`, `user_permissions` | from `PermissionsMixin` | |
| `date_joined` | datetime (UTC) | default now |
| `last_login` | datetime | from `AbstractBaseUser` |
| `password` | hashed | Argon2 hasher first (`argon2-cffi`) |

**Manager:** `create_user(email, password=None, **extra)` normalises the email and rejects empty
ones. `create_superuser(...)` forces `is_staff=is_superuser=True`.
**Admin:** registered with email/name search and filters on staff, active and language.
**Tests:** email normalisation and uniqueness regardless of case, superuser flags, the phone
validator, and the default language.

## TimeStampedModel (`core.models`), abstract
`created_at` (auto_now_add), `updated_at` (auto_now). Every later domain model inherits it. The
`created_by` FK is added per model when relevant, not in the abstract base, to avoid circular
imports with `accounts`.

## ServiceStatus, response only (not stored)
See [contracts/health.openapi.yaml](contracts/health.openapi.yaml).

| Field | Type | Notes |
|---|---|---|
| `status` | `ok` · `degraded` · `down` | `ok` if all checks pass; `down` if the database fails; `degraded` otherwise |
| `version` | string | `APP_VERSION` |
| `time` | ISO-8601 datetime | server time (UTC) |
| `checks.database` / `checks.cache` / `checks.worker` | `{status: ok\|fail, latency_ms: int, detail?: string}` | `detail` only when DEBUG or the requester is staff |

**State rules:** HTTP 200 only if `status == ok`, otherwise 503.

## Redis keys (non-relational)
| Key | Owner | TTL |
|---|---|---|
| `moc:worker:last_heartbeat` (cache DB 3) | `core.heartbeat` beat task, every 60 s | 300 s |
| `moc:health:probe` | health cache check | 10 s |
