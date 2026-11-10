# Runbook: production deploy, first run and rollback

For the **server agent** (home-cloud repo), at the server. The first PC never builds, deploys or holds secrets
(home-cloud D16, D17). Only a commit on `main` that passed the server's deploy gate (`just gate`) is deployed.
Files: `infra/docker/compose.prod.yml`, `infra/docker/.env.prod.example`, `infra/docker/caddy/Caddyfile.prod`.
Recipes refuse to run on Windows, in WSL, or without `/etc/moc/prod.env` at mode 600
(`MOC_PROD_ENV_FILE` points elsewhere if needed).

## Once: prepare the apps VM

1. Docker with the compose plugin, git and `just` installed; the app repo cloned read-only (e.g. `/srv/moc/app`).
2. Host folders exist and belong to uid/gid **999** (the app user inside the containers):
   `sudo install -d -o 999 -g 999 /srv/hdd/media/malay-online-classes/{media,video-originals,uploads}`
3. `sudo cp infra/docker/.env.prod.example /etc/moc/prod.env && sudo chmod 600 /etc/moc/prod.env`, then fill
   in every value (the file says where each comes from). The PostgreSQL database, role and extensions
   (`vector`, `pg_trgm`, `unaccent`) exist on the host (home-cloud R2).
4. Check: `just prod-smoke --url` needs a running site, so skip it now.

## First deploy

```
git fetch && git checkout <tested commit>
just build-prod                      # prints the new tag, e.g. v2026.12.01
<server backup of the database>      # empty now, but keep the habit
just migrate-prod v2026.12.01
just up-prod v2026.12.01             # waits until every service is healthy
just setup-site                      # home, legal, donate, about, menus, footer, courses and Answers sections
```

Create the first Super Admin (email sign-up codes need production email; until then mark the address verified):

```
docker exec -it moc-prod-api-1 python manage.py createsuperuser --email owner@<domain>
docker exec -it moc-prod-api-1 python manage.py grant_role owner@<domain> "Super Admin"
docker exec moc-prod-api-1 python manage.py shell -c "from allauth.account.models import EmailAddress; \
from accounts.models import User; u = User.objects.get(email='owner@<domain>'); \
EmailAddress.objects.update_or_create(user=u, email=u.email, defaults={'verified': True, 'primary': True})"
```

Then the Owner signs in on the site, opens `/admin/` and sets up the authenticator app (staff 2FA is required for
`/admin/` and `/cms-admin/`). In `/cms-admin/` → Settings → Site settings: the real **UPI ID** and payee name
(never the test ID). Grant other staff with `grant_role <email> "<role>"` (roles: `accounts/roles.py`).

Check from outside: `just prod-smoke --url https://<domain>` (pages, headers, private paths; read-only).

## Routine deploy

```
git fetch && git checkout <tested commit>
just build-prod                      # → vYYYY.MM.DD[-N]
<server backup of the database>
just migrate-prod <new tag>
just up-prod <new tag>
```

On a failed health check the previous containers have already been replaced: roll back (below). Images of earlier
tags stay on the server until the server agent prunes them; keep at least the last three.

## Rollback

```
just rollback <previous tag>
```

It refuses when the previous tag's images are gone, or when the database has migrations the previous release
doesn't know (`migration_state --check-runnable`). In that case old code can't run on the new schema: restore
the pre-deploy database backup first (server runbook), then run `just rollback <previous tag>` again.

## Monthly restore drill

After restoring last night's backup into `moc_restore_test`:

```
just restore-check postgres://<user>:<password>@<host>:5432/moc_restore_test
```

`RESTORE CHECK: PASS` and exit 0 is a good copy. It reads only counts and table names, opens both databases
read-only, and never prints the URL. If a deploy happened after the backup, add
`--backup-time <ISO time of the backup>` so newer migrations on live only warn.

## Logs and health

- `docker compose -p moc-prod -f infra/docker/compose.prod.yml --env-file /etc/moc/prod.env ps` (or `just up-prod`
  output): health of every service.
- `docker logs moc-prod-api-1` (requests), `moc-prod-worker-1` (email, search, exports), `moc-prod-worker-video-1`,
  `moc-prod-caddy-1`. Logs rotate at 10 MB × 5 per service.
- Uptime checks (server): `GET /api/v1/health/` (database and Redis), `GET /healthz` (web), and the tunnel's
  `cloudflared` metrics `/ready` on port 2000 inside the network.
- While web or the API restarts, visitors see the bilingual "We'll be back shortly" page (status 503).

## After go-live (once)

- Google Search Console and Bing Webmaster Tools: submit `https://<domain>/sitemap.xml`.
- Facebook Sharing Debugger and Google Rich Results test on a course, a lesson and a Question.
- UPI: pay ₹1 from Android and iPhone with the real UPI ID; scan the QR with three apps.
- Sign-in: Google and Facebook buttons (social-login-setup.md § Production); email sign-up code arrives
  (production-email.md § Test).
