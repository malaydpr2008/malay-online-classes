# 09 · Operations (home server)

**Hardware:** i7-4770K (4C/8T), 32 GB RAM, Ubuntu 26.04. The site runs with Docker Compose inside an Incus VM;
PostgreSQL 17 runs natively on the host. The server is built and run from the private
`malaydpr2008/home-cloud` repo (any agent may work there since 2026-12-04, home-cloud D22). **The interface between the two (versions, variables, paths, deploy rules) is the
Contract in the `home-cloud` repo, `docs/07-coordination.md`, which wins over this file where they differ.** Change it there and log the change.

**CI** (home-cloud D17, R22, R23): the repo is public and the GitHub workflow runs on GitHub-hosted runners (no
self-hosted runner anywhere). The server runs its own **deploy gate**: a throwaway VM per `main` commit runs
`just gate` (slice 014), with no GitHub runner on the server. R23 (2026-12-03) proposes that the server deploy
instead a `main` commit whose GitHub push run passed in full; the server agent decides.

## Resource budget (prod, approximate)
| Service | RAM | Notes |
|---|---|---|
| Postgres 17 (host, outside the VM) | 4–6 GB | `shared_buffers=4GB`, `effective_cache_size=16GB` |
| Redis (in the compose stack) | 512 MB limit | `maxmemory 384mb`, `volatile-lru`: only keys with an expiry (cache) are evicted, never Celery's queue (DB 4) |
| api (gunicorn, 5 workers) | 1.5 GB | |
| web (Next.js) | 0.5–1 GB | |
| worker (Celery, concurrency 1 for video, 2 for light jobs) | 2–4 GB | ffmpeg uses up to 8 threads while transcoding |
| tusd, caddy, cloudflared | < 300 MB | |
| uptime checks (server side) | small | GlitchTip not used (owner, 2026-11-10); Umami is slice 015 |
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
- **Monthly restore drill** into `moc_restore_test`, checked with `just restore-check <url>` (`manage.py restore_check`:
  read-only, counts only, exit 0/1/2; `--backup-time` when a deploy followed the backup). Steps:
  `docs/runbooks/production-deploy.md`.

## Monitoring & alerts
Uptime Kuma (HTTP checks of the home page, API health and tunnel) → Telegram/email alerts.
Errors go to the service logs (`docker logs moc-prod-<service>-1`, rotated 10 MB × 5); GlitchTip is not used for
now (owner, 2026-11-10). Disk usage alert at 80% (media grows fast).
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

## Telegram bot (slice 020)
The bot is [@MalayOnlineClassesBot](https://t.me/MalayOnlineClassesBot), owned by the owner's Telegram account. It is
not the ops alert bot.
- **Turn on:** put the token from @BotFather in the server's environment as `TELEGRAM_BOT_TOKEN`, on the server only
  (never chat, git or another PC). The next deploy registers the bot (`setup_site` runs `telegram_setup`); by hand:
  `sudo hc-apps setup`. Empty = Telegram is off and nothing about it shows on the site.
- **Needs:** outbound HTTPS to `api.telegram.org`, and the tunnel must let `POST /api/v1/telegram/webhook/` through
  without a browser check.
- **Is it working?** `/cms-admin/` → Settings → Telegram shows the bot, whether it receives messages, Telegram's last
  delivery error, counts, and a test message button. A missing token, a token of another bot or Telegram being down
  never fails a deploy.
- **Replace the token** (leaked, or the bot moved): @BotFather → `/revoke`, put the new one on the server, deploy. The
  webhook secret follows by itself; members stay connected.
- **Groups and posts** (slice 021): two beat jobs, `telegram.due` (each minute: scheduled posts, and posts a stopped
  worker left) and `telegram.check_chats` (daily: titles, rights, member counts). Posts go out on the default `worker`. A
  post left "Sending" for over 10 minutes means that worker or beat is down. "Not sure" beside a chat is not an error of
  the server: Telegram never answered, and staff decide.
- **Events and messages to members** (slice 022): `telegram.due` also makes the reminders and picks up a message to
  members that a stopped worker left (at most a minute later). 5,000 members take about 4 minutes, in tasks of 10
  seconds on the default `worker`. Button taps need `callback_query` in the webhook; `telegram_setup` asks for it on
  each deploy.
- **Automatic posts** (slice 023): a third beat job, `telegram.notice_new` (each minute), makes drafts about new pages.
  No draft 2 minutes after publishing: beat or the default `worker` is down, the kind is set to "Nothing", or the bot may
  post in no chat. What was published while it was down is found when it runs again (up to 7 days back).

## Shreeji Tutorials institute service, formerly Vidya Setu (slices 024, 025; app `setu`)
Nothing to set up. It needs the Telegram bot (codes for heads) and one daily beat job, `setu.purge` (papers 90 days after the
decision, declined applications, expired links and codes). Papers are in PostgreSQL, so the database backup covers them.
PDFs need Pango in the API image (`apps/api/Dockerfile`); photos, papers and pictures of public pages are in PostgreSQL too
(some 150 MB for 300 students; a private folder is decided in 031).
No code arrives: Settings → Telegram shows whether the bot works; the person may have blocked the bot.
Slice 026c: the service lives under `/institute/…` (old addresses redirect in the web proxy). Once after its deploy the
owner marks Shreeji Tutorials' own centre (staff page of the institute, or `sudo hc-apps manage setu_brand_centre <slug>`);
until then `/institute` shows no Register entry. `setup_site` ends with `setu_check_names`: a name used twice under
`/institute` fails that step (an alert), changes nothing, and the new version stays.

## Shared sign-in (slice 026g)
- **Keys:** `OIDC_PRIVATE_KEYS` in the website's secrets (base64 of a JSON list of PEM keys with dates). Make one
  with `sudo hc-apps manage oidc_key new` (prints the value once). To change keys: `oidc_key new --from-env`
  (keeps the old one, so tokens already issued still check), deploy, and after a day
  `oidc_key new --from-env --drop-before <date>`. Production refuses an empty value and the test key.
- **Sites:** `sudo hc-apps manage oidc_site add <id> --name … --redirect https://… --logout https://…
  --secret-stdin` (secret ≥ 32 characters, given to the other site's own secrets). `list`, `show`,
  `set-secret`, `remove`.
- **Logs:** one line per request, `oidc site=<id> user=<id> result=ok|refused reason=…`.
- **Addresses served:** `/.well-known/openid-configuration`, `/.well-known/jwks.json`, `/identity/o/*` (Caddy → API).

## Production files (slice 014)
| What | Where |
|---|---|
| Stack | `infra/docker/compose.prod.yml` (project `moc-prod`; memory limits ≈ 10 GB total; logs 10 MB × 5) |
| Variables | `infra/docker/.env.prod.example` → the server's `/etc/moc/prod.env` (mode 600) |
| Router | `infra/docker/caddy/Caddyfile.prod` (+ `video-refuse.caddy`; CI imports `video-serve.caddy`), maintenance page `caddy/maintenance/index.html` |
| Recipes | `just build-prod`, `up-prod <tag>`, `migrate-prod <tag>`, `rollback <tag>`, `setup-site`, `restore-check <url>`, `prod-smoke` |
| Deploy gate | `just gate` (`scripts/gate/`, toolbox `infra/docker/gate/Dockerfile`; needs Docker, git, `just`) |
| Email | Brevo SMTP through `EMAIL_URL` (`docs/runbooks/production-email.md`) |
| Runbooks | `docs/runbooks/production-deploy.md`, `production-email.md`, `social-login-setup.md` § Production |

Security headers and the CSP are set by Caddy on every response except `/_next/static/*` (their bytes would count
in the home JS budget). Caddy trusts only private-network proxies and takes the visitor's address from
Cloudflare's `CF-Connecting-IP`; it sends Django exactly one `X-Forwarded-For`, and Django trusts one proxy
(`ALLAUTH_TRUSTED_PROXY_COUNT`, DRF `NUM_PROXIES`), so rate limits key on the visitor.

## Deploy (single host)
Done by `hc-apps deploy` on the server, only for a commit on `main` that passed the deploy gate: fetch it → `just build-prod`
(on the server; the first PC never builds production images or holds production secrets) → database backup →
`just migrate` → `just up-prod` → health checks → `just setup-site` (Contract 7: the default content; a failure alerts
but keeps the new version); if the new version isn't healthy, the previous images keep running. Tags: the commit and
`vYYYY.MM.DD`. Rollback: previous image tags are kept, and `just rollback <tag>` restores them. The app side of this
(`compose.prod.yml`, the recipes, the production Caddyfile) is slice 014.

While a container is replaced, Caddy holds new requests for up to 20 s instead of showing the maintenance page.
`just up-prod` reloads Caddy's settings: a changed Caddyfile alone doesn't replace its container.

The web image is built without an API, so pages that need one (`/donate`, `/blog`) are baked into it as "not found".
The web server refreshes every page once, as soon as the API answers after its start (`lib/refresh-on-start.ts`). If it
can't within 5 minutes it logs "pages were not refreshed after the start"; publishing any page does the same refresh.

## Security checklist
OS auto security updates · SSH key-only access and fail2ban · Docker containers not running as
root · secrets in `.env` with 600 permissions · Caddy security headers (CSP, HSTS,
X-Frame-Options, Referrer-Policy) · Django `SECURE_*` settings · admin path rate-limited ·
dependency updates through Dependabot.
