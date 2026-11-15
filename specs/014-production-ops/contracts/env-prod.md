# Contract: production variables (`infra/docker/.env.prod.example`)

The real file lives only in the apps VM, mode 600. **Where** says who creates the value. The repo never holds one.
`(req)` means Compose or Django refuses to start without it.

| Variable | Purpose | Where |
|---|---|---|
| `MOC_TAG` (req) | image tag to run (`vYYYY.MM.DD` or a commit) | set by the deploy (`just up-prod`) |
| `SITE_DOMAIN` (req) | public host, e.g. `example.in` | Owner (after O8) |
| `NEXT_PUBLIC_SITE_URL` (req) | `https://${SITE_DOMAIN}` (also a web build arg) | Server |
| `DJANGO_SECRET_KEY` (req) | ≥ 50 random chars | Server generates |
| `DJANGO_ALLOWED_HOSTS` (req) | `${SITE_DOMAIN},api,127.0.0.1` (no `*`; `127.0.0.1` is the `api` container's own health check) | Server |
| `CSRF_TRUSTED_ORIGINS` (req) | `https://${SITE_DOMAIN}` | Server |
| `MFA_ENCRYPTION_KEY` (req) | Fernet key (staff 2FA secrets) | Server generates |
| `CMS_REVALIDATE_SECRET` (req) | ≥ 32 random chars (API → web refresh) | Server generates |
| `TUSD_HOOK_SECRET` (req) | ≥ 32 random chars (upload hooks) | Server generates |
| `DATABASE_URL` (req) | `postgres://malay_online_classes_user:…@<host address>:5432/malay_online_classes_db` | Server (R3) |
| `REDIS_PASSWORD` (req) | Redis `requirepass` | Server generates |
| `CACHE_URL` (req) | `redis://:${REDIS_PASSWORD}@redis:6379/3` | derived |
| `CELERY_BROKER_URL` (req) | `redis://:${REDIS_PASSWORD}@redis:6379/4` | derived |
| `EMAIL_URL` (req) | `smtp+tls://<brevo login>:<brevo SMTP key>@smtp-relay.brevo.com:587` | Owner creates the Brevo key; Server stores it |
| `DEFAULT_FROM_EMAIL` (req) | `Malay Online Classes <no-reply@${SITE_DOMAIN}>` | Server |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Google sign-in (button hidden if empty) | Owner (runbook) |
| `FACEBOOK_APP_ID`, `FACEBOOK_APP_SECRET` | Facebook sign-in (button hidden if empty) | Owner (runbook) |
| `YOUTUBE_API_KEY` | playlist sync (sync off if empty) | Owner (09-ops § YouTube) |
| `CLOUDFLARED_TOKEN` (req) | named tunnel token | Server (S12) |
| `MOC_MEDIA_DIR` (req) | `/srv/hdd/media/malay-online-classes/media` | Server (Contract Storage row) |
| `MOC_VIDEO_ORIGINALS_DIR` (req) | `/srv/hdd/media/malay-online-classes/video-originals` | Server |
| `MOC_UPLOADS_DIR` (req) | `/srv/hdd/media/malay-online-classes/uploads` | Server |
| `GUNICORN_WORKERS` | default 3 | optional |
| `CELERY_CONCURRENCY` | default 2 | optional |
| `SEARCH_EMBEDDER` | default `onnx`; `off` = word search only | optional |
| `DJANGO_SETTINGS_MODULE` | fixed `config.settings.prod` in the compose file, not in `.env` | — |

Never in production: `ENABLE_DUMMY_SOCIAL`, `YOUTUBE_FIXTURES`, `NEXT_PUBLIC_DEV_ROUTES=true`, any `CI_*` variable.
