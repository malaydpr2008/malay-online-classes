---
name: new-cms-block
description: Scaffold a new Wagtail StreamField block and its matching Next.js component, translations, preview and tests, following docs/06-cms-blocks.md. Use when adding or changing a CMS or lesson block.
argument-hint: "<BlockName> [variants...]"
---

# New CMS block

The block's spec is its row in `docs/06-cms-blocks.md`. Add the row first if it is missing.

Create or update all of these. A block is incomplete if any are missing:
1. **Backend:** `apps/api/cms/blocks/<snake_name>.py`. A `StructBlock` that includes `CommonOptionsBlock` (theme, spacing, width, anchor_id, visible_on). Images require alt text. Register it in the right StreamField(s): page body and/or lesson body subset.
2. **API shape:** a `get_api_representation` that returns a stable JSON shape (no raw HTML except sanitised rich text). Add a pytest test in `apps/api/cms/tests/test_blocks.py` that asserts the JSON shape.
3. **Frontend:** `apps/web/src/blocks/<BlockName>.tsx`. A server component unless it is interactive (then a small client island). Use only design tokens (`src/styles/tokens.css`: `bg-surface`, `text-muted`, `bg-accent`…); it must render in light and dark and in Devanagari. Don't import `next/link`; use `Link` from `@/i18n/navigation`. Register it in `apps/web/src/blocks/registry.ts` along with the TS type.
4. **i18n:** fixed UI strings in `apps/web/messages/en.json` and `hi.json` under `blocks.<BlockName>` (`just i18n-check`). If a *client* component needs them, add `blocks` to `CLIENT_NAMESPACES` in `src/components/shell/LocaleDocument.tsx`. Server components don't need that.
5. **Preview:** add every variant × theme to the `/dev/blocks` gallery fixtures.
6. **Test:** a Vitest render test in `apps/web/tests/unit/` (each variant renders, a11y roles are present; pattern: `tests/unit/shell.test.tsx`).
7. **Budget:** keep heavy or interactive code out of the shared bundle (home JS ≤ 150 KB, CLS 0). Check with `just lighthouse` when a block lands on the home page.
8. If you change an existing block's schema, write a data migration and note it in the PR.

Finish by running `just ci` (and `just e2e` if a page changed).
