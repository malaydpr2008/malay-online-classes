# Validation Record: Foundation (Slice 000)

Results of the [quickstart.md](quickstart.md) checks. Environment: Windows 11 PC, Docker Desktop
(Compose v5.3), central database hub (`postgres` pgvector/pg17 and `redis` 7 on `shared_data_net`).

## US1: one-command environment (validated 2026-11-02)

| Check | Result | Status |
|---|---|---|
| `just db-bootstrap` | `shared_data_net ok · role malay_online_classes_user ok · db malay_online_classes_db ok · extensions: vector pg_trgm unaccent ok`; a re-run changes nothing | ✅ |
| Cold `just dev-up` (first image build) | Not cleanly timed. The first two runs also hit two bugs, fixed since: `.next` volume permissions and the Caddy healthcheck using IPv6 `localhost`. Image builds took about 3–4 min of the 421 s first run. Re-measure on the next fresh clone (T070) | ⚠️ |
| Warm `just dev-up` | **37 s** and 46 s (target < 2 min) | ✅ |
| `GET /api/v1/health/` via the router | HTTP 200 `ok`; database 8–10 ms, cache 10–12 ms, worker 31 ms after the `limit=1` ping fix | ✅ |
| `GET /api/v1/health/live/` | HTTP 200 `{"status":"ok"}` | ✅ |
| Web reload after an edit | **0.5–1.0 s** (5 runs) with the webpack dev server polling every 300 ms (target < 5 s). Turbopack polling measured about 40 s and was rejected (research R3) | ✅ |
| API reload after an edit | **2.1 s** (Django StatReloader) | ✅ |
| Redis disconnected from `shared_data_net` | HTTP 503 `degraded`, `cache: fail`, `worker: fail` (the broker is Redis), `database: ok`; response in 1.5 s; liveness still 200; recovers automatically on reconnect | ✅ |
| Postgres disconnected | HTTP 503 `down`, `database: fail`; recovers on reconnect | ✅ |
| `just dev-down` | All `moc-*` containers removed; hub `postgres` and `redis` still up and healthy | ✅ |
| Stack-not-running guard | `just migrate` with the stack down → `environment not running — run "just dev-up" first`, exit 1 | ✅ |
| `just migrate` / `just seed` | Migrations applied; dev superuser created (idempotent) | ✅ |
| Internal hook through the router | `POST /api/v1/internal/uploads/hook/` → 404 (blocked by Caddy) | ✅ |
| tus endpoint | `OPTIONS /uploads/` → 200, `Tus-Version: 1.0.0` | ✅ |
| Production settings guard | `config.settings.prod` with `DJANGO_DEBUG=true` → `ImproperlyConfigured: Unsafe production settings` | ✅ |
| Dev stack RAM at idle | about 1.1 GB total (web 760 MB, worker 150 MB, api 120 MB, beat 66 MB, caddy 14 MB, tusd 9 MB); target < 3 GB | ✅ |
| API test suite | 42 passed (user model, health contract, prod settings guard, heartbeat, upload hook) | ✅ |

### Fixes made during validation
- The host DB URL uses `127.0.0.1`, not `localhost`. On Windows, `localhost` tries IPv6 `::1` first and costs about 5 s per connection.
- The web dev image pre-creates `.next` owned by `node`, so its anonymous volume is writable.
- The Caddy healthcheck uses `127.0.0.1`, because Alpine resolves `localhost` to IPv6.
- The worker health ping uses `limit=1`, which brought latency from about 1 s to about 30 ms.
- Web dev uses the polling webpack dev server on Windows (see research R3).

### Open items
- Lint config (ruff line length, import order) is in US4, T057. 24 style findings at line length 100 are pending.
