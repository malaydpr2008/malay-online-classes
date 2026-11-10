# Contract: `just` recipes for production and the gate

| Recipe | Runs on | Does | Exit |
|---|---|---|---|
| `just gate` | gate VM (or any Linux with Docker) | Builds the gate image, runs `scripts/gate/steps.sh` steps in order (parity, API lint/format, mypy, migrations check, API tests incl. model test, schema validate, web lint, prettier, typecheck, unit tests, i18n, build, client freshness, `caddy validate`, E2E on `compose.ci.yml` with `--workers=2`), prints the summary, removes everything it started | 0 all pass; 1 any fail; 2 setup error (Docker missing) |
| `just build-prod` | server only | Refuses on Windows/WSL or without the prod env file (R13). Builds `moc-api`, `moc-api-video`, `moc-web` from HEAD with the prod build args; tags `{sha}` and the next free `vYYYY.MM.DD[-N]`; prints the tag | 0 / 1 |
| `just up-prod tag` | server | `MOC_TAG=tag docker compose -f compose.prod.yml --env-file <prod env> up -d --wait`; prints health | 0 healthy; 1 otherwise |
| `just migrate-prod tag` | server | One-off `api` container of `tag`: `manage.py migrate --noinput` (run after the server's backup) | 0 / 1 |
| `just rollback tag` | server | Refuses if any `tag` image is missing or `migration_state --check-runnable` fails with that image; else `up-prod tag` | 0 / 1 |
| `just setup-site` | server (first deploy) and prod-smoke | `manage.py setup_site` in the running api | 0 / 1 |
| `just restore-check target_url` | server (monthly drill) | `manage.py restore_check --target <url>` in a one-off api container (live DB from `DATABASE_URL`) | 0 pass; 1 fail |
| `just prod-smoke [--unsafe] [--rollback] [--url URL]` | first PC (Part A) or server (`--url` only) | See research R14 | 0 / 1 |

Contract variables used by the recipes: `MOC_PROD_ENV_FILE` (default `/etc/moc/prod.env`). Compose project name:
`moc-prod`.
