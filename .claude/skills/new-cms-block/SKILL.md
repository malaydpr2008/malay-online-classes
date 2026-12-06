---
name: new-cms-block
description: Scaffold a new Wagtail StreamField block and its matching Next.js component, translations, preview and tests, following docs/06-cms-blocks.md. Use when adding or changing a CMS or lesson block.
argument-hint: "<BlockName> [variants...]"
---

# New CMS block

The block's spec is its row in `docs/06-cms-blocks.md` and `specs/002-cms-core-home/contracts/blocks.md`.
Add the rows first if they are missing. Copy an existing block of similar shape (e.g. `callout`).

Create or update all of these. A block is incomplete if any are missing:
1. **Backend:** `apps/api/cms/blocks/<snake_name>.py` — a `LibraryBlock` subclass (it adds the shared
   `options` child) with `api_component = "<Name>Block"`. Optional text: `CharBlock(required=False, default="")`
   (wagtail-localize can't extract `None`). Images: `ImageBlock(...)` (alt required unless decorative);
   links: `LinkBlock()`; buttons: `CtaBlock()`; rich text: `SafeRichTextBlock()`. Register it in
   `PageBodyBlock` in `apps/api/cms/blocks/__init__.py` (and in `ColumnContentBlock` / `TabContentBlock` if it is a
   simple block, and in `LessonBodyBlock` if it belongs to the lesson subset of `docs/06-cms-blocks.md`). Blocks that
   list other content (e.g. `course_listing.py`) resolve it in `get_api_representation` and stay out of lessons.
2. **API shape:** the JSON Schema is generated from the block (`cms/schema.py`). If `get_api_representation`
   changes a field, declare it in `api_fields` (or `api_schema()`). Add a shape test in
   `apps/api/cms/tests/test_blocks.py` (`check_against_schema`). Then `just makemigrations cms` and `just gen-client`.
3. **Frontend:** `apps/web/src/blocks/<Name>.tsx` with `BlockProps<"<type>">`. A server component with **no client
   components inside** (Next puts every client component of the CMS route into its entry chunk, i.e. onto the home
   page, even through `dynamic()`). Interactivity: native HTML (`<details>`, `popover`, scroll-snap), or mark working
   HTML `data-enhance="<name>"` and add a handler to `components/shell/enhance-script.ts` (+ a test in
   `tests/unit/enhance-script.test.ts`). Never a `<script>` tag in the block; `suppressHydrationWarning` on elements the
   handler changes.
   Tokens only (`bg-surface`, `text-muted`, `bg-accent`…), light/dark/block themes, Devanagari. Links via
   `CmsLink` / `CtaButton`, images via `Picture`, rich text via `RichText`. Register it in `src/blocks/registry.ts`.
4. **i18n:** fixed UI strings in `apps/web/messages/en.json` and `hi.json` under `blocks.<name>` (`just i18n-check`).
   Blocks are server components and read them directly; never add `blocks` to `CLIENT_NAMESPACES`.
5. **Preview:** add every variant to `gallerySamples()` in `apps/web/src/blocks/fixtures.ts` (themes are automatic);
   check `/dev/blocks` and `/hi/dev/blocks`.
6. **Test:** Vitest in `apps/web/tests/unit/blocks-library.test.tsx` (variants render; roles/labels; keyboard
   behaviour for interactive blocks). The fixtures test fails until step 5 is done.
6a. **Picker help (018b):** one plain sentence (≤ 120 characters: what the block is for) under its type in
   `BLOCK_HELP` (`apps/api/cms/blocks/help.py`), and its picture: `sudo hc-dev exec malay-online-classes -- just
   shots-up`, then on the host `just block-shots` (retakes every picture from the first `/dev/blocks` example) and
   commit `apps/api/cms/static/cms/block-previews/<type>.jpg`. `cms/tests/test_picker_help.py` fails until both exist.
7. **Budget:** zero client JS from blocks (home JS ≤ 153,600 B on CI, CLS 0); CI's Lighthouse job measures the
   seeded home.
8. If you change an existing block's schema, write a data migration and note it in the PR.

Finish with `just verify --fast` (and `just verify` if a page or the gallery changed).
