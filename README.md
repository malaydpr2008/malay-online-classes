# Malay Online Classes

Free video and text courses in English and Hindi, plus management of the institute's offline
classes. Self-hosted.

## Status
Planning is complete. Implementation proceeds slice by slice; see [docs/08-slice-roadmap.md](docs/08-slice-roadmap.md).

## Documentation
| | |
|---|---|
| [Vision & scope](docs/00-vision.md) | [Architecture](docs/01-architecture.md) · [ADRs](docs/adr/) |
| [Course structure design](docs/02-course-structure.md) | [Domain model](docs/03-domain-model.md) |
| [Roles & permissions](docs/04-roles-permissions.md) | [Information architecture & design](docs/05-information-architecture.md) |
| [CMS block library](docs/06-cms-blocks.md) | [Institute management](docs/07-institute.md) |
| [Slice roadmap](docs/08-slice-roadmap.md) | [Operations](docs/09-ops.md) |
| [Constitution](.specify/memory/constitution.md) | [Agent guide](CLAUDE.md) |

## Tech
Next.js · Django + DRF + Wagtail · PostgreSQL (pgvector) · Redis · Celery · ffmpeg/HLS · tusd ·
Caddy · Cloudflare Tunnel · Docker.

## Getting started (after slice 000)
```bash
# needs the central database hub (postgres + redis on the docker network shared_data_net)
cp .env.example .env          # fill in the values
just db-bootstrap             # verify/create network, DB role, database, extensions (idempotent)
just dev-up
```
Tooling: Docker, `just`, `uv`, Node 24, Spec Kit (`specify`).
