# ADR-0001 · Wagtail as headless CMS and content admin
- **Status:** Accepted · 2026-11-02

## Context
The admin must edit every page with flexible, good-looking blocks, and must manage course
structures, media and roles. Building a block editor, revisions, previews, scheduling and a
moderation workflow from scratch would take months.

## Decision
Use **Wagtail** inside the Django project as a headless CMS. Pages and course content are Wagtail
models with **StreamField**. Next.js renders blocks through a 1:1 component registry. Wagtail
admin is the main content admin. `wagtail-localize` provides en/hi translation.

## Consequences
+ Revisions, drafts, preview, scheduled publishing, workflows, subtree page permissions, image
  renditions and an audit log come for free.
+ The same block library serves CMS pages and text lessons.
− Wagtail admin styling is limited to branding. Institute high-frequency flows get a custom Next.js staff UI.
− Block schema changes need data migrations (handled by the `new-cms-block` skill and tests).
