# Validation Record: Layout tools for editors (Slice 018a)

## Summary: success criteria (2026-12-06)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 editor builds a landing page | reference page built and submitted in the CMS in < 30 min, no help, first try | Every piece of the US4 composition is an ordinary block choice in the page editor (Section, Button row, card styles, Saved block chooser); `seed_cms --layout-sample` builds the same page from those blocks only (`test_the_sample_uses_every_layout_tool`). The Owner's timed, untrained run has **not been done yet** | ⏳ Owner |
| SC-002 existing pages unchanged | home, `/institute`, `/donate`, `/about`, an article look the same | **Markup:** `legacy-markup.test.tsx` froze the rendered HTML of every block with CMS buttons or cards (20 variants, commit `bf496ec7`, before any 018a change); the snapshot is unchanged and passes on the branch. **Styles:** the branch adds 17 CSS lines and removes none (`globals.css`, `tokens.css`). **Look:** ui-shots of the home, `/institute`, `/donate`, `/about` and `/blog/how-to-study-maths` (en/hi × light/dark × 360/1280) reviewed. Pixel "before" shots on `main` (T002) were replaced by the frozen markup, which is the stronger check | ✅ |
| SC-003 a11y | 0 axe violations on the sample page, `/dev/blocks`, `/dev/ui` in en/hi × light/dark; AA for every button style × theme | `ui-a11y` runs axe on every `ALL_ROUTES` entry (new group `layout`: `/landing-sample`, `/landing-sample/more`; `/dev/blocks`, `/dev/ui` in `preview`): pass in CI run 47617727921 (all three E2E shards). `tokens-contrast.test.ts` checks every button style × theme and the overlay token: pass | ✅ |
| SC-004 budgets | home JS ≤ 150 KB and not larger than before; CLS ≤ 0.1, LCP ≤ 2.0 s on home and the sample page | CI run 47617727921 (`42e7bad3`): every Lighthouse leg passed its gates, including `en` and `hi` (home: script ≤ 153,600 B, LCP ≤ 2.0 s with real throttling, CLS ≤ 0.1) and the new gating `landing` leg on `/landing-sample` (same gates). Blocks add no client JS (server components only), so the home bundle is unchanged by construction. The run kept its reports on the runner, so exact bytes and milliseconds aren't recorded here | ✅ |
| SC-005 saved block change | every page using it updated within 10 s | Publishing, unpublishing and deleting a saved block call `revalidate.schedule()` (tag `cms`, the 10 s rule of slice 002): pytest `test_publish_unpublish_and_delete_refetch_the_website`. Pages read only the live version | ✅ |
| SC-006 API cost | ≤ 1.2× the same content inlined | `just layout-load` on the CI stack (clean seed, production image), 100 runs each, medians: en 21.4 vs 22.2 ms (0.96×), hi 25.9 vs 20.8 ms (1.25×), en 21.3 vs 18.6 ms (1.15×), hi 24.4 vs 21.1 ms (1.16×); mean 1.13×. One extra query per page (any number of placements). Before `42e7bad3` the loader took two queries: 1.16–1.30× | ✅ (one run at 1.25×, inside run-to-run noise: single inlined reads peaked at 135–151 ms) |

## Tests

- `just verify --fast` (dev VM, `4d10900c`): API **1,818 passed**, 10 skipped (pytest, 66 min in the VM); web **785 passed** (56 files);
  ruff, mypy, ESLint, Prettier, i18n (en = hi keys), contract (`gen-client` clean), gate parity.
- After `42e7bad3`: `test_saved_block.py` + `test_layout_sample.py` 29 passed (new `test_loading_saved_blocks_is_one_query`).
- New suites: `cms/tests/test_section.py`, `test_buttons.py`, `test_card_styles.py`, `test_saved_block.py`,
  `test_layout_sample.py`; web `section.test.tsx`, `layout-options.test.tsx`, `legacy-markup.test.tsx`; E2E `layout.spec.ts`.

## Constitution re-check (after implementation)

| Principle | Result |
|---|---|
| I. API-first | Placements are resolved by the API (`cms.blocks.saved`); legacy buttons are upgraded by the API (`CtaBlock._upgrade`); the web renders what it gets |
| II. Vertical slices | specify → clarify (4 owner answers) → plan → tasks → analyze (I1, I2 applied) → implement (5 stories) → converge (no gaps) |
| III. Test-first | Every block shape is schema-checked; resolution, review, permissions, revalidation, query count and the sample page have pytest; markup frozen before the change |
| IV. Bilingual, structured | Saved blocks are translatable (Hindi, else English); every new string in en and hi; one React component per new block (#38, #40; #39 is transparent) |
| V. Premium, accessible, fast | Kit and tokens only; AA checked for every style × theme; server components, no client JS; new Lighthouse leg `landing` |
| VI. Secure, private | Saved blocks follow page review (Editors submit, Reviewers publish); previews are token-keyed, `no-store`, `noindex` |
| VII. Self-hosted | No new service, origin or dependency |
| VIII. Simplicity | Wagtail snippets, workflow, reference index and revisions reused; no page builder |
| IX. Automate | `seed_cms --layout-sample`, `layout_timing` / `just layout-load`, ui-shots group `layout`, CI seeds the sample |

## Quickstart results per story

| Story | Result |
|---|---|
| US1 Section | ✅ six layouts × six themes, alignment, background photo with overlay, heading; stacks at 360 px; empty sections render nothing; refused inside itself and in lessons |
| US2 Buttons and cards | ✅ 4 styles × 3 sizes × icons; Button row #40; plain / outlined / elevated cards on the five grid blocks; legacy buttons unchanged |
| US3 Saved block | ✅ draft → review → publish; placement in pages, articles and Section columns; Hindi version or English; usage listed by the reference index; preview from the admin |
| US4 Sample page | ✅ `/landing-sample` and `/more` (en + hi) from library blocks only; seeded in CI; Lighthouse `landing`; E2E |
| US5 Previews | ✅ `/dev/blocks` and `/dev/ui` show every option (ui-shots `preview`) |

## UI review (`/ui-review /landing-sample`, ui-shots)

- Shots: `layout` (16), `institute`, home, `/about`, `/donate`, an article, `/dev/ui` (8), `/dev/blocks` at 360 px (4).
  All pass the checklist. One recorded note: size **S** buttons are 36 px tall (WCAG 2.2 AA asks 24 px; our aim is
  44 px). S is an editor's opt-in for dense rows; the default is L.
- `/dev/blocks` at 1280 px can't be captured as one image: the gallery is 255,637 px tall (about 327 million pixels,
  over Chromium's limit; 360 px works at 115 million). Its scroll width equals the viewport at both widths.

## Decisions and known issues

- **Legacy buttons are read, never rewritten:** `primary` → solid/lg/arrow-right, `secondary` → outline/lg
  (`CtaBlock._upgrade`); editors' next save stores the new values.
- **Saved blocks load in one query per page** (found by `layout_timing`): the chosen rows and their versions in the
  reader's language and English come back together; the revision join only in previews. Nested placements (a saved
  Section holding one) take a second round.
- **Publish permissions are created by the migration** (`cms.0021`): Wagtail adds snippet publish/lock perms only
  after `post_migrate`, too late for the role grants.
- **T002 replaced** by the frozen markup snapshot (see SC-002).
- Local E2E: the dev VM has no browser libraries; ui-shots ran from the host against the VM's CI stack through a
  temporary port forward. The account-menu shot needs a sign-up, which failed through the forward (environmental,
  not 018a); E2E in CI covers it.

## CI

- Run 47617711714 (push before the `full-ci` label): cancelled when the labelled run started.
- Run 47617727921 (`42e7bad3`, `full-ci`): **every check passed**: API 32 min, Web 1.5 min, Contract, E2E shards
  1–3 (12 / 13 / 7 min) and all Lighthouse legs, including the new `landing` leg.
