# Tasks: Layout tools for editors (Slice 018a)

**Input**: `specs/018a-layout-tools/` (spec, plan, research, data-model, contracts, quickstart)

**Tests**: required by constitution III and the plan's acceptance table. Domain tests (nesting guards, legacy mapping,
saved-block resolution, permissions, workflow) are written before or alongside the code.

**Format**: `- [ ] Tnnn [P] [USx] description with path`. `[P]` = can run in parallel (different files, no unfinished
dependency).

**Where to run**: the server's dev VM (`sudo hc-dev exec malay-online-classes -- …`). Run `just dev-restart` after
switching to the branch. Use `/new-cms-block Section`, `/new-cms-block ButtonRow` and `/new-cms-block SavedBlock` for
the three blocks. Commit per story (`feat: … (018a USx)`), `just verify --fast` after each, `just verify` when a story
adds E2E.

## Phase 1: Setup

- [X] T001 Before changing any block, record legacy markup: Vitest `apps/web/tests/unit/legacy-markup.test.tsx` renders `Hero` (primary + secondary), `CtaBanner` (2 buttons, each variant), `ImageTextSplit` (with button), `FeatureGrid`, `Testimonials` (wall, carousel, single), `InstructorSpotlight` (grid), `GoalProgress`, `SupportersWall` with today's fixture values from `apps/web/src/blocks/fixtures.ts` and stores `renderToStaticMarkup` output as inline snapshots; commit on the slice branch first so later stories prove byte-identical output (research R14, SC-002)
- [X] T002 [P] On `main` (CI-like stack), run `just ui-shots home-shell institute donate blog` and keep `.verify/ui-shots/` as `.verify/ui-shots-before/` (not committed) for the wrap-up comparison — replaced by the frozen markup snapshot `legacy-markup.test.tsx` (validation.md SC-002)
- [X] T003 [P] Add `cms.preview.savedBlock` ("Preview of a saved block: {name}" / "सहेजे गए ब्लॉक का प्रीव्यू: {name}"; the expired text reuses `cms.preview.expired*`) to `apps/web/messages/en.json` and `hi.json` (server-only namespace, not in `CLIENT_NAMESPACES`); `just i18n-check`
- [X] T004 [P] Add `just layout-load` to `justfile`: runs management command `layout_timing` in the API container (built in T040)

## Phase 2: Foundational (blocks all stories)

- [X] T005 Write `apps/api/cms/tests/test_streams.py`, then `apps/api/cms/blocks/streams.py`: `LibraryStreamBlock(blocks.StreamBlock)` whose `get_api_representation` drops children whose value representation is `None` (a block declares "nothing to show" by returning `None`) and calls an overridable `resolve_children(stream)` hook before serialising (used by saved blocks in US3); make `PageBodyBlock`, `ArticleBodyBlock`, `ColumnContentBlock` subclass it with no behaviour change for existing blocks (existing API snapshot tests stay green)
- [X] T006 Teach `apps/api/cms/schema.py` stream unions to skip members flagged `api_transparent = True` (the saved-block placement, R1) and to emit distinct components for two block classes sharing one stream `type` name (`section` → `SectionBlock` / `ArticleSectionBlock`); test in `apps/api/cms/tests/test_schema.py`

**Checkpoint**: `just verify --fast` green; `just gen-client` produces no diff.

## Phase 3: User Story 1 - An editor lays out a section as a grid (P1) 🎯 MVP

**Goal**: Section block #38 on pages and articles. **Independent test**: add a Section of each layout and theme in the
CMS, publish, check phone/desktop, en/hi, light/dark.

- [X] T007 [US1] Write `apps/api/cms/tests/test_section.py` (layouts `1 · 1-1 · 2-1 · 1-2 · 1-1-1 · 1-1-1-1`; "columns: 1–4 items; more items than the layout's column count → validation error; fewer → the missing columns are empty"; API pads `columns` to the layout count with `{"blocks": []}`; Section with all columns empty → left out of the stream; `heading` is `null` when eyebrow, title and subtitle are all empty; nested blocks keep `options`; `SectionContentBlock` has no `hero`, `announcement`, `continue_learning`, `section`, `columns`; `ArticleSectionContentBlock` is the article set minus `section`; lessons and course about streams unchanged)
- [X] T008 [US1] `/new-cms-block Section`: `apps/api/cms/blocks/section.py` with `SectionHeadingBlock` (`eyebrow`, `title`, `subtitle` CharBlocks `required=False, default=""`, `align` start/center), `SectionColumnBlock` (`blocks` stream, api component `SectionColumn`), `SectionBlock(LibraryBlock)` (`heading`, `layout` default `1-1`, `align` start/center/end default `start`, `background = ImageBlock(optional=True, widths=(800, 1200, 1600, 2400))`, `columns` ListBlock min 1 max 4, `clean()` column-count check with an editor-friendly message, `get_api_representation` padding and empty → `None`; Meta icon `doc-full`, label "Section (band with columns)"), and `ArticleSectionBlock` (column stream = article set minus section); add `section` to `PageBodyBlock` and `ArticleBodyBlock` in `apps/api/cms/blocks/__init__.py`; `just makemigrations` (StreamField definitions) and `just gen-client`
- [X] T009 [P] [US1] Add `--section-overlay` to `apps/web/src/styles/tokens.css` and extend `apps/web/tests/unit/tokens-contrast.test.ts`: for each theme scope (default, muted, accent, brand, dark, gradient) × light/dark, blend the theme background at `--section-overlay` over `#000` and over `#fff` and require AA for text, muted text, link, solid (accent) and outline button colours and the focus ring; set the smallest passing value rounded up to 0.01 (research R7)
- [X] T010 [US1] Web `apps/web/src/blocks/Section.tsx` (server): heading via `SectionHeading`; `@container` wrapper; grid classes per contracts/blocks.md table; `items-start|center|end`; one `min-w-0` div per column with `BlockStream nested`; background `Picture` (`absolute inset-0 -z-10 h-full w-full object-cover`, `priority` only when `index === 0`, `sizes="100vw"`) plus overlay div using `--section-overlay`; `FRAME_CLASS.section` adds `relative isolate overflow-hidden` when a background is present; register in `apps/web/src/blocks/registry.ts`; empty-section collapse rule in `apps/web/src/styles/globals.css` next to the existing `section[data-block]:has(> div:empty)` rule
- [X] T011 [P] [US1] Vitest `apps/web/tests/unit/section.test.tsx`: each layout → its classes; each align; background renders picture + overlay and `priority` only at index 0; an empty column renders an empty cell; heading omitted when `null`; renders no client component (no `"use client"` import chain: reuse the server-only guard helper)
- [X] T012 [P] [US1] Fixtures in `apps/web/src/blocks/fixtures.ts` for `/dev/blocks`: every layout, every theme, every align, a background photo variant, an article-width variant (inside a `max-w-3xl` container), Devanagari text in columns
- [X] T013 [US1] E2E `apps/web/e2e/layout.spec.ts` (US1 part) against `/dev/blocks` fixtures: at 390 px columns stack in order; at 1280 px `2-1` columns are side by side with ≈2:1 widths; `1-1-1-1` shows 2×2 at 800 px container width; no horizontal overflow at any width; import `test`/`expect` from `e2e/helpers/test.ts`
- [X] T014 [US1] `just verify --fast` (and `just verify` for the E2E); commit `feat: section block #38 (018a US1)`

## Phase 4: User Story 2 - An editor styles buttons and cards from fixed choices (P1)

**Goal**: style/size/icon on every CMS button, Button row #40, card styles on five grid blocks; existing pages
unchanged. **Independent test**: legacy markup snapshots (T001) still pass; every option renders and passes AA.

- [X] T015 [US2] Write `apps/api/cms/tests/test_buttons.py`: `CtaBlock` choices `style` solid · outline · ghost · link (default solid), `size` sm · md · lg (default lg), `icon` "" or one of `BUTTON_ICONS`; legacy stored `{"style": "primary"}` reads as solid/lg/`arrow-right` and `{"style": "secondary"}` as outline/lg/"" through `to_python` and `bulk_to_python` (page body, a revision's `as_object()`, a wagtail-localize translation source); API `Cta` = `{link, style, size, icon|null}`; a page saved after reading writes the new values
- [X] T016 [US2] In `apps/api/cms/blocks/common.py`: `BUTTON_ICONS = ["arrow-right", "external-link", "download", "play", "whatsapp", "phone", "mail", "map-pin", "calendar", "heart", "book-open"]`; `CtaBlock` gains `size`, `icon`, new `style` choices and the legacy mapping (research R8), help text "Small buttons suit dense rows on desktops; use medium or large on phones"; update `api_schema`; update writers of legacy values in `apps/api/cms/seed_content.py`, `apps/api/institute/content.py` and any test factories (`grep -rn '"primary"\|"secondary"' apps/api`); `just gen-client`
- [X] T017 [US2] Write `apps/api/cms/tests/test_card_style.py`, then add `CardStyleBlock` (`card_style`: plain · outlined · elevated, default `elevated`, help "Elevated is the standard look") in `common.py` and add it to `apps/api/cms/blocks/feature_grid.py`, `testimonials.py`, `instructor_spotlight.py`, `goal_progress.py`, `supporters_wall.py`; stored values without it read as `elevated`; `just gen-client`
- [X] T018 [US2] `/new-cms-block ButtonRow`: `apps/api/cms/blocks/button_row.py` `ButtonRowBlock(LibraryBlock)` (`buttons` = ListBlock(`CtaBlock(optional=False)`) "1–3", `align` start · center · end default start; unresolved links dropped; no buttons → `None`); add `button_row` to `PageBodyBlock`, `ArticleBodyBlock`, `ColumnContentBlock` and the Section column streams; pytest in `apps/api/cms/tests/test_button_row.py`; `just gen-client`
- [X] T019 [P] [US2] Kit: `apps/web/src/components/ui/card.tsx` `CardVariant` gains `outlined` (`border border-border bg-surface`) and `plain` (`bg-transparent`); `default` unchanged; `/dev/ui` (`apps/web/src/app/[locale]/dev/ui/…`) shows every card variant and every button variant × size with and without an icon; `ui-kit-guard.test.ts` stays green
- [X] T020 [US2] Web `apps/web/src/blocks/icons.ts` `BUTTON_ICONS` (Lucide: ArrowRight, ExternalLink, Download, Play, MessageCircle, Phone, Mail, MapPin, Calendar, Heart, BookOpen) and `apps/web/src/components/cms/CmsLink.tsx` `CtaButton` (style → kit variant map, size from value, icon `aria-hidden` `size-5`/`size-4` for sm, arrows after the label, others before); Vitest `apps/web/tests/unit/cta-button.test.tsx` and `icons-parity.test.ts` (web list equals the OpenAPI enum)
- [X] T021 [US2] Web `apps/web/src/blocks/ButtonRow.tsx` (flex wrap gap-3, justify by align) + registry + fixtures (every style × size × icon on default, brand, dark and accent themes); Vitest `apps/web/tests/unit/button-row.test.tsx`
- [X] T022 [US2] Pass `card_style` through `cardClasses()` in `apps/web/src/blocks/FeatureGrid.tsx`, `Testimonials.tsx`, `InstructorSpotlight.tsx` (grid only), `GoalProgress.tsx`, `SupportersWall.tsx` (map plain → `plain`, outlined → `outlined`, elevated → `default`); fixtures for each style; Vitest `apps/web/tests/unit/card-style.test.tsx`
- [X] T023 [US2] Confirm T001 snapshots unchanged (legacy fixtures fed through the new API shape: `primary` → solid/lg/arrow-right); extend `tokens-contrast.test.ts` with every button style on every theme × light/dark including the `ghost` hover and `link` underline
- [X] T024 [US2] `just verify --fast`; commit `feat: button styles, button row #40, card styles (018a US2)`

## Phase 5: User Story 3 - An editor saves a block once and uses it on many pages (P2)

**Goal**: `SavedBlock` snippet with review, translation, usage, preview; placements resolved by the API.
**Independent test**: a saved block on two pages and an article updates everywhere after one approved change; Hindi
shows Hindi or English.

- [X] T025 [US3] Write `apps/api/cms/tests/test_saved_block.py` (model, permissions, workflow, resolution, guards; see plan table) before T026–T031
- [X] T026 [US3] Model `SavedBlock(WorkflowMixin, DraftStateMixin, LockableMixin, RevisionMixin, PreviewableMixin, TranslatableMixin, models.Model)` in `apps/api/cms/models.py`: `name` Char(120) required (translatable), `purpose` Text(300) blank (synchronised), `content` StreamField(`SavedContentBlock`, `min_num=1, max_num=1`) where `SavedContentBlock` = page library minus `hero`, `announcement`, `continue_learning`, `saved_block` (in `apps/api/cms/blocks/__init__.py`); `Meta(TranslatableMixin.Meta)`, ordering `name`, verbose name "Saved block"; `__str__` = name; panels name, purpose, content; `just makemigrations`
- [X] T027 [US3] Data migration `apps/api/cms/migrations/00xx_savedblock_permissions_workflow.py`: permissions (Super Admin, Admin: add/change/delete/publish/lock/view · Content Editor: add/change/view · Reviewer: change/publish/view · Writer: view) and `WorkflowContentType` linking the existing "Review before publishing" workflow to `SavedBlock`; `setup_site` asserts the workflow link idempotently; update `docs/04-roles-permissions.md`
- [X] T028 [US3] `apps/api/cms/wagtail_hooks.py` snippet viewset "Saved blocks" (translatable listing, columns name/purpose/status/locale, search on name, icon `doc-empty-inverse`); place it in `apps/api/workspace/menu.py` `GROUPS`/`ORDER` beside the other content snippets (`test_every_item_is_grouped`)
- [X] T029 [US3] `/new-cms-block SavedBlock`: `apps/api/cms/blocks/saved.py` `SavedBlockChooserBlock(SnippetChooserBlock("cms.SavedBlock"))` with `api_transparent = True`, label "Saved block", help "Shows the saved block's published version; edit it under Saved blocks"; resolver `resolve(stream_values, language, preview)` batched in one query by `translation_key` + locale (live Hindi → live English → none; preview → latest revisions; research R3, R10), recursing into Section columns; hook it into `LibraryStreamBlock.resolve_children`; add `saved_block` to `PageBodyBlock`, `ArticleBodyBlock`, `SectionContentBlock`, `ArticleSectionContentBlock`
- [X] T030 [US3] Guards: `SectionBlock.clean()` refuses a placement whose saved block (live or latest) holds a `section` ("“{name}” is a Section; sections can't go inside a section"); the resolver drops such placements inside Section columns at render time; a `cms/preview.py` context variable `preview_active()` set by `cms_preview` (and the new saved-block preview) so the resolver uses latest revisions there
- [X] T031 [US3] Revalidation: `apps/api/cms/signals.py` schedules `revalidate.schedule()` on Wagtail `published` and `unpublished` signals for `SavedBlock` and on its `post_delete`; tests in `test_saved_block.py` (`django_capture_on_commit_callbacks`)
- [X] T032 [US3] Usage: test that the reference index lists a saved block's placements in a page, an article and a Section column (`ReferenceIndex.get_references_to(saved)`), and that the delete view shows them; fix extraction if `SnippetChooserBlock` inside `ListBlock`/nested streams isn't indexed
- [X] T033 [US3] Preview (contracts/api.md): `SavedBlock.serve_preview()` stores the form's block JSON in the cache under a random token (`CMS_PREVIEW_MAX_AGE`) and returns a redirect page to `{WEB}/{locale}/cms-preview/saved-block?token=…`; view `cms_saved_block_preview` in `apps/api/cms/views.py` + `urls.py` (200 `{language, name, body}`, 404 `preview_expired`, `no-store`, `noindex`); pytest; `just gen-client`
- [X] T034 [US3] Web route `apps/web/src/app/[locale]/(site)/cms-preview/saved-block/page.tsx` (dynamic, `robots: noindex`, notice `cms.savedPreview.notice`, `BlockStream` of `body`, expired message) and `getSavedBlockPreview(token)` in `apps/web/src/lib/cms.ts`
- [X] T035 [US3] Query count test: a page with 1 and with 10 placements (some inside Section columns) serialises in the same number of queries; translation test with wagtail-localize: translate a saved block to Hindi, check `/api/v1/cms/pages/?path=…&locale=hi` shows Hindi, and English when the Hindi version is unpublished
- [X] T036 [US3] E2E `apps/web/e2e/layout.spec.ts` (US3 part, CI stack after T038): the seeded sample promo appears on `/landing-sample` and `/landing-sample/more` (sample-only pages, so existing pages stay unchanged for SC-002); `/hi/landing-sample` shows its Hindi text
- [X] T037 [US3] `just verify --fast` (+ `just verify`); commit `feat: saved blocks #39 with review and translation (018a US3)`

## Phase 6: User Story 4 - An editor builds a whole landing page without code (P2)

**Goal**: a reference landing page built only from library blocks, checked by axe and Lighthouse. **Independent
test**: `/landing-sample` en/hi × light/dark passes axe; Lighthouse leg `landing` passes.

- [X] T038 [US4] `seed_cms --layout-sample` in `apps/api/cms/management/commands/seed_cms.py` (+ helper in `apps/api/cms/seed_content.py`): refuses production (`core.seeding.refuse_in_production`), idempotent; publishes saved block "Sample promo" (CTA banner, en + hi) and `StandardPage` `/landing-sample` (en + hi) with: hero; Sections in all six layouts across themes default, muted, brand, accent, dark, gradient; one background photo (generated like `--gallery-sample`); button rows covering solid/outline/ghost/link × S/M/L with icons; feature grid outlined, testimonials plain, instructor grid elevated; the saved block; a closing CTA band; also publishes a child page `/landing-sample/more` (en + hi) placing the same saved block inside a Section column (never touches existing pages or articles, SC-002); test `apps/api/cms/tests/test_layout_sample.py`
- [X] T039 [US4] CI: `infra/docker/compose.ci.yml` seed command `seed_cms --gallery-sample --layout-sample`; `.github/workflows/ci.yml` Lighthouse matrix `{ name: landing, path: /landing-sample }` (gating); `scripts/gate/steps.sh` needs nothing (no Lighthouse in the gate; `check-gate-parity` stays green); `apps/web/e2e/helpers/routes.ts` group `layout` with `/landing-sample` (and `ui-shots` group)
- [X] T040 [US4] Management command `apps/api/cms/management/commands/layout_timing.py` (`just layout-load`): median of 20 cache-miss API reads of `/landing-sample` vs a copy with every saved block inlined (built in memory, not saved), plus query counts; prints a table for `validation.md` (SC-006)
- [X] T041 [US4] `just verify`; commit `feat: sample landing page and checks (018a US4)`

## Phase 7: User Story 5 - The team previews every option (P3)

**Goal**: `/dev/blocks` and `/dev/ui` show every option; axe covers them. **Independent test**: open both in en/hi,
light/dark; `e2e/ui-a11y.spec.ts` group `preview` green.

- [X] T042 [US5] Check `/dev/blocks` lists every Section layout/theme/align/background variant, the button row matrix, each card style and a saved-block example (the resolved block with a caption "Saved block"); `/dev/ui` every button variant × size × icon and every card variant; extend `ui-kit-guard.test.ts` coverage lists if they enumerate variants; production build still 404s both (existing test)
- [X] T043 [US5] `just ui-shots preview layout`; `/ui-review /landing-sample` and `/ui-review /dev/blocks`; fix findings; commit `feat: previews of every layout option (018a US5)`

## Phase 8: Polish & cross-cutting

- [X] T044 [P] Docs: `docs/06-cms-blocks.md` (status 018a; catalogue rows 38 Section, 39 Saved block, 40 Button row; shared button and card options; "Planned layout tools" → built; allowed-where table), `docs/03-domain-model.md` (SavedBlock), `docs/04-roles-permissions.md` (saved blocks), `CLAUDE.md` § Layout tools (slice 018a) (resolver rule, nesting rules, legacy button mapping, overlay token, `--layout-sample`, `layout-load`), `docs/08-slice-roadmap.md` 018a status
- [X] T045 Wrap-up measurements in `specs/018a-layout-tools/validation.md` (format of `specs/018-blog/validation.md`): home JS bytes before/after, Lighthouse `landing` and home legs, `layout-load` table, ui-shots before/after comparison (T002), the Owner's timed landing-page build (SC-001); home-cloud `docs/07-coordination.md` Log entry by PR (new snippet, migrations, no production content change)

## Dependencies

- Phase 1 → Phase 2 → stories. T001 must land before any block changes.
- US1 needs Phase 2. US2 needs Phase 2 (T018 adds `button_row` to Section streams, so after T008).
- US3 needs US1 (Section guards, column streams) and Phase 2 (`resolve_children`, transparent schema members).
- US4 needs US1–US3 (the sample uses every tool). US5 runs alongside each story's fixtures and closes after US4.
- Polish after all stories.

## Parallel examples

- Phase 1: T002, T003, T004 beside T001.
- US1: T009 (tokens) beside T008 (API); T011 and T012 together after T010.
- US2: T019 (kit) beside T015–T017 (API); T021 and T022 after T020.
- US3: T028 (admin) and T034 (web preview route) beside T029–T031.

## Implementation strategy

MVP = Phases 1–3 (Section block: the biggest layout gain). Then US2 (buttons, cards, button row), US3 (saved blocks
with review), US4 (the sample landing page that proves the acceptance), US5 previews and polish. Each story ends green
and committed.
