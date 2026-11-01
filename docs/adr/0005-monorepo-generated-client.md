# ADR-0005 · Monorepo with a generated API client
- **Status:** Accepted · 2026-11-02

## Decision
A single repository holds `apps/web`, `apps/api`, `packages/api-client` and `infra`. The
TypeScript client is generated from the Django OpenAPI schema (`drf-spectacular` →
`openapi-typescript` + `openapi-fetch`) by `just gen-client`. CI fails if the generated client
differs from what is committed.

## Consequences
+ The web app and the future RN app share types, and contract drift is caught in CI.
+ One spec branch can change API and UI together, which suits vertical slices.
