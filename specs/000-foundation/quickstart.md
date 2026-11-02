# Quickstart & Validation: Foundation (Slice 000)

How to show that the slice works end to end. For now, run the commands on **this Windows PC**
in Git Bash, with Docker Desktop running. Later the same steps work on the home server. `<HOST>`
is `localhost` here, or the server's LAN IP later.

## Prerequisites (once)
- Docker Desktop (WSL2 backend) with Compose v2, `git`, `just` (`winget install Casey.Just`), `uv`, Node 24 with `corepack enable` (for pnpm)
- The central database hub is running (`postgres`, `redis` on `shared_data_net`)
- Already done on this PC on 2026-11-02: database `malay_online_classes_db`, role `malay_online_classes_user`, and the extensions. Credentials are in `.env`

## Setup
1. Merge `.env.example` into the existing `.env` (keep the DB and Redis URLs), fill in the remaining required keys ([contracts/env.md](contracts/env.md))
2. `just db-bootstrap` → prints `shared_data_net ok · role malay_online_classes_user ok · db malay_online_classes_db ok · extensions: vector, pg_trgm, unaccent ok` (nothing to create on this PC)
3. `just dev-up` → prints `web/api/worker/beat/tusd/caddy healthy` and `http://<HOST>:8080`
4. `just migrate && just seed`
5. `uv tool install pre-commit && pre-commit install`

## Validate by user story

### US1: one-command environment
| Check | Expected |
|---|---|
| `time just dev-up` (second run) | < 2 min, all services healthy |
| `curl -s http://<HOST>:8080/api/v1/health/` | HTTP 200, `status: ok`, checks database/cache/worker all `ok`, `version` set ([contract](contracts/health.openapi.yaml)) |
| Edit the `home.heroTitle` text in `apps/web/messages/en.json`, then refresh | New text visible in < 5 s |
| Add a field to the health response in `core/views.py`, then curl again | Change visible with no restart |
| `docker network disconnect shared_data_net <redis>`, then curl health | HTTP 503, `status: degraded`, `cache.status: fail`, other checks `ok`; `/api/v1/health/live/` still 200. Reconnect afterwards |
| `just dev-down` then `docker ps` | No `moc-*` containers; the shared Postgres and Redis are still running |

### US2: bilingual shell
| Check | Expected |
|---|---|
| Open `/` | English shell, `<html lang="en">`, hero and nav visible |
| Open `/hi` | All shell text in Hindi, Devanagari renders correctly, `<html lang="hi">` |
| Click the language toggle on `/courses` | Lands on `/hi/courses`. Revisiting `/` redirects to `/hi` (cookie) |
| Set OS dark mode, hard reload | Dark theme from the first paint (no flash) |
| Choose "Light" in the toggle, reload | Stays light |
| DevTools at 360 px | Bottom tab bar visible, no horizontal scroll, content not covered |
| Keyboard only: Tab from page load | The skip link comes first; every control has a visible focus ring |
| Open `/courses` and `/random-xyz` | Coming-soon page (200) / branded not-found page (404) |

### US3: contract and client
| Check | Expected |
|---|---|
| `just gen-client && git status --short packages/api-client` | No changes (byte-identical) |
| Footer badge in dev | Green "API healthy". Stop `api` and it shows "API unavailable" within 30 s (polls every 15 s) |
| `http://<HOST>:8080/api/docs/` | Swagger UI lists `health_readiness` and `health_liveness` |

### US4: quality gate
| Check | Expected |
|---|---|
| `just ci` | Green locally |
| Push the branch to GitHub | All CI jobs green in < 10 min |
| Push a commit that adds a key only to `en.json` | The `web` job fails on the i18n check, naming the key |
| Push a model field change without a migration | The `api` job fails on `makemigrations --check` |
| Change a serializer without regenerating the client | The `contract` job fails with a diff |
| Try to commit a file named `.env.local` | The pre-commit hook blocks it |

### US5: task commands
| Check | Expected |
|---|---|
| `just` | All recipes from [contracts/tasks.md](contracts/tasks.md), each with a description |
| `just dev-down && just migrate` | Exits 1 with `environment not running — run "just dev-up" first` |

## Success criteria mapping
SC-001 is timed by following the README on a fresh clone · SC-002 is covered by US1 rows 1–3 ·
SC-003 by the LHCI report in the CI `e2e` job artifact · SC-004 by `just i18n-check` · SC-005 by
the CI duration · SC-006 by the US4 failure rows · SC-007 by the Playwright mobile project plus
the 360 px check.
