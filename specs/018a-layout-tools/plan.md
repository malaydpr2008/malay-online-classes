# Implementation Plan: Layout tools for editors (Slice 018a)

**Branch**: `018a-layout-tools` | **Date**: 2026-12-06 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/018a-layout-tools/spec.md`

## Summary

Editors get layout freedom inside the design system. A **Section** block (#38) draws a themed band, optionally over a
photo with a fixed theme overlay, holding a grid of nested blocks in six set layouts; the grid responds to the width it
has (container queries), so it also works inside the article column. A **Saved block** (#39) is a translatable snippet
with drafts and the "Review before publishing" workflow; pages and articles place it with a chooser, and the API
replaces each placement with the block it holds, so clients render it like any inline block. A **Button row** (#40)
places one to three buttons anywhere. Every CMS button gets style (solid · outline · ghost · link), size (S/M/L) and an
optional icon, with legacy values read as today's look; five grid blocks get a card style (plain · outlined ·
elevated). Everything is server-rendered from the kit and tokens: zero new client JavaScript. A dev/CI sample landing
page exercises every option for axe and Lighthouse.

## Technical Context

**Language/Version**: Python 3.13, TypeScript strict

**Primary Dependencies**: Django 5.2, DRF, drf-spectacular, Wagtail 8.1 (StreamField, snippets with draft state,
workflows, reference index), wagtail-localize 1.14; Next.js 16, Tailwind v4 (container queries built in), lucide-react
(server-rendered icons). **No new dependency.**

**Storage**: PostgreSQL: one new table `cms_savedblock` (+ Wagtail revision/workflow rows); data migration for its
permissions and workflow assignment. Block shape changes live in StreamField JSON (no schema migration; legacy button
values read through `CtaBlock.to_python`, R8). Redis: preview tokens in the cache (10 min).

**Testing**: pytest (block validation, legacy mapping, saved-block resolution and fallback, nesting guards,
permissions/workflow, reference index, revalidation signals, query counts, seed), Vitest (Section layout and alignment
classes, button and card mapping, icon list parity, legacy markup snapshots, overlay contrast in
`tokens-contrast.test.ts`, `ui-kit-guard` coverage of `/dev/ui`), Playwright + axe (`layout.spec.ts`, route group
`layout` en/hi × light/dark), Lighthouse CI leg `landing` (gating).

**Target Platform**: Docker in the server's dev VM; production deploys `main` after green CI (home-cloud Contract)

**Project Type**: Web application (`apps/api`, `apps/web`, `packages/api-client`)

**Performance Goals**: home first-load JS unchanged (≤ 150 KB); `/landing-sample` LCP ≤ 2.0 s, CLS ≤ 0.1 (gating);
page API time with saved blocks ≤ 1.2× the inlined equivalent; constant query count per page for 1–10 placements

**Constraints**: blocks server-only, no scripts, no client components; tokens and kit only; no free colours/sizes;
lessons and course "about" unchanged; existing pages render byte-identical markup for legacy values

**Scale/Scope**: 5 stories, 29 FRs; 3 new blocks (#38 Section ×2 variants, #39 placement, #40 Button row), 1 snippet
model, 1 changed shared block (`Cta`), 5 blocks gain `card_style`, 1 staff preview endpoint + 1 web preview route,
1 seed option, 1 Lighthouse leg

## Constitution Check

*GATE: passed before Phase 0; re-checked after Phase 1 design (no change).*

| Principle | How this slice complies | Status |
|---|---|---|
| I. API-first, one backend | Saved-block resolution, language fallback, nesting rules, legacy mapping, column padding and empty-section removal are decided in the API; OpenAPI carries every new shape ([contracts/blocks.md](contracts/blocks.md)); the web maps values to kit classes only | ✅ |
| II. Vertical slices | Spec Kit flow on `018a-layout-tools`; each story demoable with `seed_cms --layout-sample` | ✅ |
| III. Test-first where it matters | Nesting guards, saved-block permissions/workflow/fallback and legacy mapping get pytest first; each story has an E2E or API acceptance test (table below) | ✅ |
| IV. Bilingual, structured | Saved blocks are translatable snippets (wagtail-localize); still structured StreamField blocks, no HTML; one block = one component (the placement is transparent, R1); new strings en + hi | ✅ |
| V. Premium, accessible, fast | Kit + tokens only; overlay contrast proven per theme over black and white; axe on every option en/hi × light/dark; zero client JS; gating Lighthouse leg | ✅ |
| VI. Secure, private | Saved blocks go through review like pages (Content Editor can't publish); staff 2FA unchanged; Wagtail logs every snippet action; preview tokens random, short-lived, `no-store`, `noindex` | ✅ |
| VII. Self-hosted | No new service; cache entries in the existing Redis | ✅ |
| VIII. Simplicity | Wagtail snippets, workflows and reference index reused; read-time legacy mapping instead of a StreamField migration; no dependency | ✅ |
| IX. Automate | `/new-cms-block` for #38, #39, #40; `seed_cms --layout-sample`; `just layout-load`; ui-shots group `layout` | ✅ |

## Complexity Tracking

| Deviation | Why needed | Simpler alternative rejected because |
|---|---|---|
| Stream API representation substitutes saved blocks (a custom `get_api_representation` on three streams) | clients render saved blocks with no new component or request (R1) | a wrapper block makes every client re-enter the stream and adds a union to keep in step |
| Read-time legacy mapping in `CtaBlock.to_python` | no visual change, covers revisions and translation sources (R8) | a StreamField data migration rewrites every revision for a rename and is harder to reverse |
| Saved-block preview endpoint + web route | Reviewers must see a draft promo in the real design before approving (R13) | Django template preview wouldn't look like the site |

## Project Structure

### Documentation (this feature)

```text
specs/018a-layout-tools/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md (next)
├── contracts/blocks.md · contracts/api.md
└── checklists/requirements.md
```

### Source Code (repository root)

```text
apps/api/cms/
├── blocks/common.py          # CtaBlock style/size/icon + legacy to_python, BUTTON_ICONS, CardStyleBlock
├── blocks/section.py         # SectionBlock, ArticleSectionBlock, column streams, clean() guards (new)
├── blocks/saved.py           # SavedBlockChooserBlock, resolver (batched, language/preview aware), stream mixin (new)
├── blocks/button_row.py      # ButtonRowBlock (#40) (new)
├── blocks/feature_grid.py · testimonials.py · instructor_spotlight.py · goal_progress.py · supporters_wall.py  # card_style
├── blocks/columns.py         # ColumnContentBlock += button_row
├── blocks/__init__.py        # streams gain section, saved_block, button_row; SavedContentBlock
├── models.py                 # SavedBlock snippet (+ serve_preview)
├── preview.py                # preview context variable + saved-block preview tokens (new)
├── views.py · urls.py        # cms_saved_block_preview
├── signals.py                # SavedBlock published/unpublished/deleted → revalidate
├── wagtail_hooks.py          # SavedBlock snippet viewset ("Saved blocks" menu item, placed by workspace/menu.py)
├── schema.py                 # new components; stream unions exclude saved_block (resolved)
├── migrations/               # 00xx_savedblock, 00xx_savedblock_permissions_workflow
├── seed_content.py · management/commands/seed_cms.py   # new button values; --layout-sample
├── management/commands/setup_site.py (or content helper) # assert workflow on SavedBlock
└── tests/                    # test_section, test_saved_block, test_buttons, test_card_style, test_layout_sample
apps/api/institute/content.py # button values written in the new vocabulary
apps/api/workspace/menu.py    # place "Saved blocks" in GROUPS/ORDER

apps/web/src/
├── blocks/Section.tsx · blocks/ButtonRow.tsx (new) · blocks/registry.ts · blocks/fixtures.ts · blocks/icons.ts (BUTTON_ICONS)
├── blocks/FeatureGrid.tsx · Testimonials.tsx · InstructorSpotlight.tsx · GoalProgress.tsx · SupportersWall.tsx  # card_style
├── components/cms/CmsLink.tsx       # CtaButton: style/size/icon
├── components/ui/card.tsx · ui/button.tsx (no change expected) · app/[locale]/dev/ui (all variants)
├── app/[locale]/(site)/cms-preview/saved-block/page.tsx (new) · lib/cms.ts (getSavedBlockPreview)
├── styles/tokens.css (--section-overlay) · styles/globals.css (empty-section collapse)
└── messages/en.json, hi.json        # cms.savedPreview.*
apps/web/tests/unit/  section · button-row · cta-button · card-style · icons-parity · legacy-markup · tokens-contrast (overlay)
apps/web/e2e/         layout.spec.ts · helpers/routes.ts (group `layout`: /landing-sample, /hi/landing-sample)
infra/docker/compose.ci.yml   # seed_cms --gallery-sample --layout-sample
.github/workflows/ci.yml      # Lighthouse leg { name: landing, path: /landing-sample } (gate parity: Lighthouse is CI-only)
justfile                      # layout-load
docs/                         # 03 (SavedBlock), 04 (saved block permissions), 06 (status 018a, catalogue 38–40, shared button/card options), 08 (018a status), CLAUDE.md (slice 018a section)
```

**Structure Decision**: everything lives in the `cms` app (blocks and the snippet are generic CMS tools); content
helpers in `institute` only change their button vocabulary.

## Strings (en / hi)

Reader-facing text in the new blocks is editor content. New message keys: `cms.savedPreview.notice` ("Preview of a
saved block: {name}" / "सहेजे गए ब्लॉक का पूर्वावलोकन: {name}") and `cms.savedPreview.expired` (reuses the page
preview's expired wording if one exists). CMS admin labels and help texts are English (Wagtail admin language), written
for non-technical editors (FR-026).

## API endpoints (OpenAPI)

- Changed components: `PageBodyBlock`, `ArticleBodyBlock` (gain `section`, `button_row`), `Cta` (style/size/icon),
  `Column` (gains `button_row`), `FeatureGridBlock`, `TestimonialsBlock`, `InstructorSpotlightBlock`,
  `GoalProgressBlock`, `SupportersWallBlock` (`card_style`). New: `SectionBlock`, `ArticleSectionBlock`,
  `SectionColumn`, `ButtonRowBlock`.
- New: `GET /api/v1/cms/saved-block-preview/?token=` ([contracts/api.md](contracts/api.md)).
- `just gen-client` regenerates `packages/api-client`; the Contract job checks no diff.

## How each acceptance criterion is proven

| Spec item | Proof |
|---|---|
| US1, FR-001–009 | pytest `test_section` (layouts, column count refused, padding to layout count, empty section omitted, nested options, no section/columns/page-level children, saved-with-section refused and dropped, article variant content set); Vitest `section` (layout × align classes, background + overlay + priority only at index 0, empty column); E2E `layout.spec.ts` (phone stacks in order, desktop side by side, 4 quarters 2×2 at tablet) |
| US2, FR-017–022, SC-002 | pytest `test_buttons` (legacy primary/secondary mapping in pages, revisions and translation sources; new choices; icons list), `test_card_style` (default elevated, stored values without it); Vitest `cta-button`, `card-style`, `icons-parity`, `legacy-markup` (byte-identical vs snapshots from `main`), `tokens-contrast` (every button style × theme × light/dark), `button-row`; ui-shots before/after in validation.md |
| US3, FR-010–016, SC-005 | pytest `test_saved_block` (resolution in en/hi/fallback, unpublished/deleted omitted, preview uses latest revision, no saved-in-saved, permissions per role, workflow assigned and Content Editor can't publish, reference index usage, revalidation on publish/unpublish/delete, constant query count 1–10 placements, preview token endpoint 200/404); E2E `layout.spec.ts` (saved promo appears on two pages and an article, in Hindi on `/hi`) |
| US4, FR-029, SC-001, SC-004, SC-006 | `seed_cms --layout-sample` test (idempotent, refuses production, every option present); axe on `/landing-sample` en/hi × light/dark; Lighthouse leg `landing` (gating); `just layout-load` in validation.md; Owner build-through timed at wrap-up |
| US5, FR-027 | `/dev/blocks` fixtures for every layout/theme/align/background, button row, card styles; `/dev/ui` every button variant × size × icon and card variant; `ui-kit-guard` coverage; axe on both (group `preview`); production build 404 (existing test) |
| FR-023–026, FR-028, SC-003 | `ui-tokens-guard`, `ui-kit-guard`, `blocks` ESLint server-only rules; pytest streams: lessons/about unchanged; `just i18n-check`; `/ui-review /landing-sample` |

## Performance budgets

- **Home JS:** unchanged. Section, Button row and the card/button options are server components in the existing
  registry; icons render as inline SVG on the server; nothing joins the shell, `CLIENT_NAMESPACES` or a client
  component. The saved-block preview route is its own route (no shared chunk).
- **LCP/CLS:** a Section's background photo is lazy unless the Section is first (then `priority`, like the Hero); the
  photo fills the Section's own box (no shift); `sizes="100vw"` with renditions up to 2400 px. Lighthouse leg
  `landing` gates it.
- **API:** saved blocks resolved in one batched query per page (R10); ISR caches the page; tag purge on change.

## Production and coordination

- Deploy runs migrations (new table, permissions, workflow assignment) and `setup_site`, which asserts the workflow on
  `SavedBlock`. Existing content needs no migration (legacy buttons read as before). No server change; a Log entry in
  home-cloud `docs/07-coordination.md` records the new snippet and that no production content changes.
