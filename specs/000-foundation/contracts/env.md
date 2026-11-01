# Contract: Environment settings (`.env`, Slice 000)

`.env` lives at the repo root. It is never committed, and on Linux it has permissions 600. A
partial `.env` with the hub DB and Redis URLs already exists on the dev PC.
`.env.example` MUST list every key below with a comment and a safe placeholder.
**Required** keys have no default, and services fail fast with an error that names the missing key.

| Key | Required | Example / default | Used by |
|---|---|---|---|
| `COMPOSE_PROJECT_NAME` | | `moc` | compose |
| `APP_VERSION` | | set by `just` from `git describe` | api, web |
| `DEV_HTTP_PORT` | | `8080` | caddy (published port) |
| `DEV_BIND_IP` | | `127.0.0.1` on the dev PC; the server's LAN IP later | caddy |
| `PG_CONTAINER` | | `postgres` (hub default) | db-bootstrap |
| `REDIS_CONTAINER` | | `redis` (hub default) | db-bootstrap |
| `PG_SUPERUSER` | | `hub_admin` (hub default) | db-bootstrap (only used when something must be created) |
| `DATABASE_URL_HOST` | | same as `DATABASE_URL` with `localhost` | tools running on the host (psql, IDE) |
| `DJANGO_SETTINGS_MODULE` | | `config.settings.dev` | api, worker, beat |
| `DJANGO_SECRET_KEY` | ✅ | 50+ random chars | api |
| `DJANGO_DEBUG` | | `true` in dev | api |
| `DJANGO_ALLOWED_HOSTS` | ✅ | `localhost,192.168.1.10,moc.lan` | api |
| `DATABASE_URL` | ✅ | `postgres://malay_online_classes_user:<pw>@postgres:5432/malay_online_classes_db` | api, worker, beat |
| `CACHE_URL` | ✅ | `redis://:<REDIS_PASSWORD>@redis:6379/3` | api |
| `CELERY_BROKER_URL` | ✅ | `redis://:<REDIS_PASSWORD>@redis:6379/4` | api, worker, beat |
| `DEV_ADMIN_EMAIL` / `DEV_ADMIN_PASSWORD` | | used by `just seed` | api |
| `API_INTERNAL_URL` | | `http://api:8000` | web (server side) |
| `NEXT_PUBLIC_SITE_URL` | ✅ | `http://192.168.1.10:8080` | web (canonical, hreflang) |
| `NEXT_PUBLIC_SHOW_DEV_STATUS` | | `true` in dev | web |
| `TUS_MAX_SIZE` | | `21474836480` (20 GB) | tusd |
| `TUSD_HOOK_SECRET` | ✅ | random 32+ chars | tusd (sends it as a header), api (verifies it) |

The hostnames `postgres` and `redis` are the **container names on `shared_data_net`**. Change them if
your existing containers are named differently.
