# 09 · Operations (home server)

**Hardware:** i7-4770K (4C/8T), 32 GB RAM, Ubuntu, Docker. Existing containers: PostgreSQL
(pgvector) and Redis.

## Resource budget (prod, approximate)
| Service | RAM | Notes |
|---|---|---|
| Postgres (existing) | 4–6 GB | `shared_buffers=4GB`, `effective_cache_size=16GB` |
| Redis (existing) | 256 MB | `maxmemory-policy allkeys-lru` for the cache DB. Use a separate DB index for Celery |
| api (gunicorn, 5 workers) | 1.5 GB | |
| web (Next.js) | 0.5–1 GB | |
| worker (Celery, concurrency 1 for video, 2 for light jobs) | 2–4 GB | ffmpeg uses up to 8 threads while transcoding |
| tusd, caddy, cloudflared | < 300 MB | |
| umami, glitchtip, uptime-kuma | ~1.5 GB | optional |
| **Free headroom** | ~15 GB | OS page cache helps Postgres and media |

Transcode jobs run with `nice` and lower priority so the site stays responsive.

## Networking
`cloudflared` → `caddy:80` on the internal network. Containers that join the existing DB and
Redis use the external docker network `moc_shared`:
`docker network create moc_shared && docker network connect moc_shared <postgres> && docker network connect moc_shared <redis>`.
Cloudflare settings: always HTTPS, cache rules for `/_next/static/*` and `/media/images/*`,
bypass the cache for `/api/*`. HLS segments are cached carefully (see ADR-0002).

## Databases
- Create the databases `moc_dev` and `moc_prod` and the role `moc_app` (no superuser); enable the
  extensions `vector`, `pg_trgm`, `unaccent`.
- Migrations run on deploy (`just migrate`). Destructive migrations need a backup first.

## Backups (3-2-1)
- Nightly 02:30: `pg_dump -Fc moc_prod` → restic repo on a local disk; media volume → restic.
- Weekly: restic copy to an external USB drive and an offsite target (e.g. Backblaze B2, which
  costs very little for tens of GB).
- Retention: 7 daily, 4 weekly, 6 monthly.
- **Monthly restore drill** into `moc_restore_test`, with a script that verifies row counts.

## Monitoring & alerts
Uptime Kuma (HTTP checks of the home page, API health and tunnel) → Telegram/email alerts.
GlitchTip for errors from web and api. Disk usage alert at 80% (media grows fast).
A UPS is recommended, plus enabling auto-start of the server after a power cut.

## Deploy (single host)
`git pull` → `just build-prod` → `just migrate` → `just up-prod` (rolling restart). Version tags
`vYYYY.MM.DD`. Rollback: previous image tags are kept, and `just rollback <tag>` restores them.

## Security checklist
OS auto security updates · SSH key-only access and fail2ban · Docker containers not running as
root · secrets in `.env` with 600 permissions · Caddy security headers (CSP, HSTS,
X-Frame-Options, Referrer-Policy) · Django `SECURE_*` settings · admin path rate-limited ·
dependency updates through Dependabot.
