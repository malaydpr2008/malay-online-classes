# 09 · Operations (home server)

**Hardware:** i7-4770K (4C/8T), 32 GB RAM, Ubuntu 26.04. The site runs with Docker Compose inside an Incus VM;
PostgreSQL 17 runs natively on the host. The server is built and run by a second agent from the private
`malaydpr2008/home-cloud` repo. **The interface between the two (versions, variables, paths, deploy rules) is the
Contract in the `home-cloud` repo, `docs/07-coordination.md`, which wins over this file where they differ.** Change it only through a request there.

**Two kinds of CI** (home-cloud D17): the GitHub workflow runs on the first PC (runner `dev-pc`, `infra/ci-runner/`)
for development and is not trusted for production. The server runs its own **deploy gate**: a throwaway VM per
`main` commit runs `just gate` (slice 014), with no GitHub runner on the server.

## Resource budget (prod, approximate)
| Service | RAM | Notes |
|---|---|---|
| Postgres 17 (host, outside the VM) | 4–6 GB | `shared_buffers=4GB`, `effective_cache_size=16GB` |
| Redis (in the compose stack) | 256 MB | `maxmemory-policy allkeys-lru` for the cache DB. Use a separate DB index for Celery |
| api (gunicorn, 5 workers) | 1.5 GB | |
| web (Next.js) | 0.5–1 GB | |
| worker (Celery, concurrency 1 for video, 2 for light jobs) | 2–4 GB | ffmpeg uses up to 8 threads while transcoding |
| tusd, caddy, cloudflared | < 300 MB | |
| umami, glitchtip, uptime-kuma | ~1.5 GB | optional |
| **Free headroom** | ~15 GB | OS page cache helps Postgres and media |

Transcode jobs run with `nice` and lower priority so the site stays responsive.

**Video (slice 004):** `worker-video` (queue `video`, one job at a time, `nice 10`, 6 ffmpeg threads, ≤ 2 GB)
runs the `video` image target (ffmpeg); everything else stays on the `default` worker. Originals live on the
private `video_originals` volume (never mounted in Caddy); streams in `media/videos/{token}/` take about
1–1.5× the original's size, so plan disk at ≈ 2–2.5× of everything uploaded. tusd runs as uid 999 (the api's
`app` user) to share the `uploads` volume; unfinished uploads are purged after 24 h. Caddy serves segments
`immutable` and playlists for 5 minutes.

**Sharing & SEO (slice 008):** the production web image is built with `SEO_INDEXABLE=true` (every other
build sends `X-Robots-Tag: noindex` and a blocking robots.txt). The production Caddyfile (slice 014) needs
the same `/og/*` route as `infra/docker/caddy/Caddyfile.dev`: serve `media/og/...` when the file exists,
otherwise proxy to the API, which draws the card once (libraqm0 is in the API image). Old card versions
are deleted when a new one is drawn. After go-live, submit `/sitemap.xml` once in Google Search Console and
Bing Webmaster Tools, and re-run the Facebook Sharing Debugger and Rich Results checks on the real domain.

**Search (slice 010, ADR-0014):** the API image downloads `multilingual-e5-small` (int8 ONNX, ~135 MB) from
huggingface.co at build time, pinned and SHA-256-checked (`apps/api/search/fetch_model.sh`), so the build machine needs
that host. Each `api` and `worker` process that loads it uses about +400 MB (≈ 2 GB for 3 gunicorn workers and 2 worker
children); gunicorn warms it per worker (`config/gunicorn.py`). Gunicorn runs `gthread` workers with 4 threads
each: searches mostly wait on PostgreSQL, and threads share the process's one copy of the model. Beat runs `search.embed_pending` every 2 minutes and
`search.prune` nightly. `manage.py search_index --status` shows indexed / pending / failed; `--rebuild` re-indexes
without truncating (search keeps answering); `SEARCH_EMBEDDER=off` turns meaning matching off (word search only).
PostgreSQL needs `vector`, `pg_trgm` and `unaccent` (already in the contract) and a UTF-8 ctype for Hindi.

## Networking
`cloudflared` → `caddy:80` on the internal network. **Production does not use the central database hub or
`shared_data_net`** (dev PC only): the api reaches the host's PostgreSQL 17 through `DATABASE_URL`, and `redis` is a
service inside `compose.prod.yml` (`CACHE_URL` DB 3, `CELERY_BROKER_URL` DB 4). The server agent creates the database,
role and extensions. Media, video originals and uploads are HDD folders mounted into the VM, passed to compose by
path variables in `infra/docker/.env.prod.example` (slice 014).
Cloudflare settings: always HTTPS, cache rules for `/_next/static/*` and `/media/images/*`,
bypass the cache for `/api/*`. **Self-hosted video must not be public through the tunnel** (see the correction in ADR-0002): Cloudflare's free plan doesn't allow it.

## Databases
- Database `malay_online_classes_db`, role `malay_online_classes_user` (no superuser; CREATEDB on the dev PC only, for tests); extensions
  `vector`, `pg_trgm`, `unaccent`. Redis: DB 3 = cache, DB 4 = Celery.
- Migrations run on deploy (`just migrate`). Destructive migrations need a backup first.

## Backups (3-2-1)
Run by the server (home-cloud S08, S09). No paid storage and no card.
- Continuous: pgBackRest. Nightly 02:30: `pg_dump -Fc malay_online_classes_db` and the media folders → restic on the HDD.
- Copies: encrypted restic on a USB drive, plus an off-site copy once there are real users. **Never on the dev PC**,
  which is untrusted (home-cloud D16).
- Retention: 7 daily, 4 weekly, 6 monthly.
- **Monthly restore drill** into `moc_restore_test`; the app supplies the row-count check script (slice 014).

## Monitoring & alerts
Uptime Kuma (HTTP checks of the home page, API health and tunnel) → Telegram/email alerts.
GlitchTip for errors from web and api. Disk usage alert at 80% (media grows fast).
A UPS is recommended, plus enabling auto-start of the server after a power cut.

## YouTube playlist sync (slice 007a)
Read-only YouTube Data API v3 with a server key; no billing and no OAuth.
1. [Google Cloud console](https://console.cloud.google.com/) → new project (e.g. `malay-online-classes`).
2. APIs & Services → Library → **YouTube Data API v3** → Enable.
3. Credentials → Create credentials → **API key** → Restrict key: API restrictions = YouTube Data API v3 only;
   application restriction = the server's public IP (prod).
4. Put it in `.env` as `YOUTUBE_API_KEY=` and restart api, worker and beat. Never commit it.
5. `just yt-check <playlist URL>` prints what the key can read (unlisted? Hindi?) and the units used.

The daily run is at 03:30 IST (beat `ytsync-daily`). Free allowance 10,000 units/day (resets at midnight Pacific);
a 200-video playlist costs 9 units, and the site stops itself at `YOUTUBE_DAILY_UNIT_CEILING` (2,000). Rejected keys
and the ceiling email the Admins once; the "YouTube sync" admin page shows units used today. Dev and CI read recorded
responses (`YOUTUBE_FIXTURES`, refused by prod settings).

## Deploy (single host)
Done by the server agent, only for a commit on `main` that passed the server's deploy gate: fetch it → `just build-prod`
(on the server; the first PC never builds production images or holds production secrets) → database backup →
`just migrate` → `just up-prod` → health checks; on failure the previous images keep running. Tags: the commit and
`vYYYY.MM.DD`. Rollback: previous image tags are kept, and `just rollback <tag>` restores them. The app side of this
(`compose.prod.yml`, the recipes, the production Caddyfile) is slice 014.

## Security checklist
OS auto security updates · SSH key-only access and fail2ban · Docker containers not running as
root · secrets in `.env` with 600 permissions · Caddy security headers (CSP, HSTS,
X-Frame-Options, Referrer-Policy) · Django `SECURE_*` settings · admin path rate-limited ·
dependency updates through Dependabot.
