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
| `just test` | Runs API pytest and web vitest on the host (no stack needed; pytest is pinned to `config.settings.test`) | 0 when all pass |
| `just lint` / `just fmt` | Lint and type-check (ruff, mypy, ESLint, Prettier, tsc) / auto-fix formatting | 0 when clean |
| `just i18n-check` | Checks that the en and hi key sets match | 0 when they match |
| `just e2e` | Builds the web app for production and runs Playwright; Playwright starts and stops the server on :3100 (no stack needed) | 0 when all pass |
| `just e2e-ci` | Same as the CI E2E job: `compose.ci.yml` (production images, own Postgres + Redis) on :8090, Playwright, then tears the stack down | 0 when all pass |
| `just lighthouse` | Production build plus both Lighthouse gates (simulated budgets + real-throttling LCP) | 0 when both pass |
| `just ci` | Local copy of the CI api, web and contract jobs: lint, types, tests, i18n, migrations check, production build, client drift (E2E: `just e2e`) | 0 when green |
| `just slice NNN` | Prints one slice's brief from the roadmap | 0 |
