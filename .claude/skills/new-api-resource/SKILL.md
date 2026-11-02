---
name: new-api-resource
description: Scaffold a Django REST resource (model, serializer, viewset, permissions, URLs, tests) and regenerate the TS client. Use when a slice needs a new API entity or endpoint.
argument-hint: "<app> <ModelName>"
---

# New API resource

1. **Model** in `apps/api/<app>/models.py`. Fields come from `docs/03-domain-model.md`. Inherit `core.models.TimeStampedModel` (`created_at`, `updated_at`) and add a `created_by` FK where relevant (pattern: `apps/api/accounts/models.py`). Money is an integer in paise. Institute records use soft delete.
2. Write the model tests first (pattern: `apps/api/accounts/tests/test_user_model.py`), then run `just makemigrations <app>` and review the migration.
3. **Serializer(s)** in `<app>/serializers.py`: separate read and write serializers where the shapes differ. Localized fields return the requested language and fall back to English.
4. **Permissions:** a DRF permission class plus queryset scoping that follows the matrix in `docs/04-roles-permissions.md`. Never rely on the UI for this.
5. **ViewSet + router** included from `apps/api/config/urls.py` (`api_v1`), with `extend_schema` (explicit `operation_id`, `tags`, responses per status; pattern: `apps/api/core/views.py`), throttling on writes, and problem+json errors. Internal endpoints use `@extend_schema(exclude=True)`, and Caddy blocks `/api/v1/internal/*`. Every new `ChoiceField` enum gets a stable name in `SPECTACULAR_SETTINGS["ENUM_NAME_OVERRIDES"]`, or `--fail-on-warn` will fail.
6. **Audit:** register the model with auditlog if it is an institute or account entity.
7. **Tests** in `apps/api/<app>/tests/`: CRUD as each relevant role (allowed and denied), validation, and scoping ("own" records). Add the new operations to a schema contract test (pattern: `apps/api/core/tests/test_schema.py`).
8. Run `just gen-client` and commit the regenerated `packages/api-client` (CI's contract job fails on drift). Web code calls it via `@/lib/api`.
9. Run `just ci`.
