# Contract: Task recipes (`just`, Slice 000)

Every recipe has a doc comment, which `just --list` shows. Recipes marked ● need the running stack.
If the stack is not running, they exit 1 with the message `environment not running — run "just dev-up" first`.

| Recipe | What it does | Exit |
|---|---|---|
| `just` | List recipes | 0 |
| `just db-bootstrap` | Verifies the hub, and creates only what is missing: network `shared_data_net` (with PG and Redis connected), role `malay_online_classes_user` (password from `DATABASE_URL`), DB `malay_online_classes_db`, extensions `vector`, `pg_trgm`, `unaccent`. It never drops or alters anything else | 0 when ready; 1 with the reason, e.g. "hub container 'postgres' not running" or "pgvector not available" |
| `just dev-up` | Builds and starts all dev services, waits for the healthchecks, prints the URLs | 0 when healthy within 5 min |
| `just dev-down` | Stops this project's services only | 0 |
| `just ps` | Shows service status | 0 |
| `just logs [svc]` | Follows logs (default `api`) | — |
| ● `just migrate` | Applies migrations | 0 |
| ● `just makemigrations [app]` | Creates migrations | 0 |
| ● `just seed` | Creates the dev superuser from `DEV_ADMIN_EMAIL`/`DEV_ADMIN_PASSWORD` (idempotent) | 0 |
| ● `just shell` | Opens a Django shell | — |
| `just gen-client` | Generates `packages/api-client` from the API schema. Runs on the host (no stack needed), so CI uses the same command | 0 |
| `just test` | Runs API pytest and web vitest (in containers if the stack is up, otherwise on the host) | 0 when all pass |
| `just lint` / `just fmt` | Lints / auto-formats both apps | 0 when clean |
| `just i18n-check` | Checks that the en and hi key sets match | 0 when they match |
| ● `just e2e` | Runs Playwright against the running stack | 0 when all pass |
| `just ci` | Local copy of the CI run: lint, types, tests, i18n, migrations check, client drift, build | 0 when green |
| `just slice NNN` | Prints one slice's brief from the roadmap | 0 |
