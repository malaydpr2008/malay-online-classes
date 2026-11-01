---
name: new-api-resource
description: Scaffold a Django REST resource (model, serializer, viewset, permissions, URLs, tests) and regenerate the TS client. Use when a slice needs a new API entity or endpoint.
argument-hint: "<app> <ModelName>"
---

# New API resource

1. **Model** in `apps/api/<app>/models.py`. Fields come from `docs/03-domain-model.md`. Inherit `TimeStampedModel` (`created_at`, `updated_at`, `created_by`). Money is an integer in paise. Institute records use soft delete.
2. Run `just makemigrations <app>` and review the migration.
3. **Serializer(s):** separate read and write serializers where the shapes differ. Localized fields return the requested language and fall back to English.
4. **Permissions:** a DRF permission class plus queryset scoping that follows the matrix in `docs/04-roles-permissions.md`. Never rely on the UI for this.
5. **ViewSet + router** under `/api/v1/`, with `drf-spectacular` `extend_schema` tags, throttling on writes, and problem+json errors.
6. **Audit:** register the model with auditlog if it is an institute or account entity.
7. **Tests** in `apps/api/<app>/tests/`: CRUD as each relevant role (allowed and denied), validation, and scoping ("own" records).
8. Run `just gen-client` and commit the regenerated `packages/api-client`.
9. Run `just lint` and `just test`.
