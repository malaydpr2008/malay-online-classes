# Validation Record: No lost content (Slice 018d)

## Summary: success criteria

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 one-language items reachable and listed | 100 % of kinds, both directions | 49 public reads × en/hi readers × en-only/hi-only items: 98/98 (`core/tests/test_no_lost_content.py`) | ✅ |
| SC-002 preview for every page type | 14 / 14 types | 14 / 14 (`cms/tests/test_preview_all_types.py`) | ✅ |
| SC-003 a public read without the fallback fails | demonstrated once | 24/24 Question reads failed on the revert | ✅ |
| SC-004 no slower reads | within 10 % of `main` (§ Timings) | +0–46 % (4–33 ms), accepted by the owner 2026-12-09; budgets at CI | ⚠️ accepted |
| SC-005 lesson preview | < 3 s | 596 ms (E2E `admin-preview.spec.ts`, host → dev VM CI stack) | ✅ |

## CI

## Budgets

Web changes: notice and badge (server markup), view components extracted from routes, the preview route. Measured by
CI Lighthouse and the JS budget on the PR's `full-ci` run.

## Timings

`just language-load` (`manage.py language_timing`, median of 5 cache-miss runs, dev VM). The dev server is noisy:
differences under ~30 ms per request are within run-to-run variation.

**Baseline, 2026-12-08, branch at `main` behaviour** (seed: `seed`, `seed-courses`, `seed-videos`,
`seed-qa --questions 500`; 4 public courses, 540 live Questions). The `--hindi-only N` volume seed does not exist on
`main` yet (tasks T026), so the baseline runs without it; the after-run is taken twice, without and with it.

| request | en ms | en queries | hi ms | hi queries |
|---|---|---|---|---|
| catalog page 1 | 106 | 23 | 106 | 26 |
| catalog rows | 81 | 25 | 150 | 33 |
| course `algebra-basics` | 118 | 42 | 160 | 54 |
| lesson | 82 | 27 | 107 | 35 |
| answers page 1 | 91 | 13 | 126 | 18 |
| question | 124 | 17 | 148 | 26 |
| cms page `/about` | 30 | 8 | 36 | 12 |
| sitemap courses | 18 | 7 | 21 | 7 |
| sitemap lessons | 104 | 26 | 49 | 26 |

**After, 2026-12-09: interleaved A/B on the same database**. The baseline above was taken on
another day; the dev VM drifts 20–30 % between sessions (even reads this slice doesn't touch moved), so the final
comparison (a local script, `.verify/ab.sh`) runs the baseline code (`243e4367`, before any behaviour change) and the slice's code alternately,
three rounds of `language_timing --runs 15` each, in fresh containers with the dev watchers stopped. Same data on
both sides (4 public courses, 530 Questions; the same item counts were checked per read).

| request | lang | before ms | q | after ms | q | change |
|---|---|---|---|---|---|---|
| catalog page 1 | en | 68 (68/68/66) | 23 | 93 (97/88/93) | 24 | +37% |
| catalog page 1 | hi | 84 (84/70/91) | 26 | 106 (111/103/106) | 27 | +26% |
| catalog rows | en | 72 (74/72/70) | 25 | 105 (105/104/108) | 28 | +46% |
| catalog rows | hi | 94 (94/102/87) | 33 | 110 (110/115/107) | 36 | +17% |
| course | en | 102 (107/102/87) | 42 | 123 (117/144/123) | 39 | +21% |
| course | hi | 123 (114/123/125) | 54 | 151 (151/136/167) | 50 | +23% |
| lesson | en | 61 (60/61/65) | 27 | 70 (70/71/67) | 19 | +15% |
| lesson | hi | 75 (89/75/72) | 35 | 86 (86/87/83) | 25 | +15% |
| answers page 1 | en | 87 (87/87/86) | 13 | 87 (103/84/87) | 14 | +0% |
| answers page 1 | hi | 92 (86/92/108) | 18 | 100 (100/108/98) | 19 | +9% |
| question | en | 66 (65/66/69) | 17 | 74 (72/74/82) | 18 | +12% |
| question | hi | 91 (91/93/86) | 26 | 97 (96/97/97) | 26 | +7% |
| cms page | en | 20 (20/24/18) | 8 | 23 (23/21/25) | 10 | +15% |
| cms page | hi | 28 (28/29/24) | 12 | 29 (29/27/35) | 12 | +4% |
| sitemap courses | en | 13 (13/12/15) | 7 | 17 (16/17/18) | 7 | +31% |
| sitemap courses | hi | 14 (12/14/15) | 7 | 19 (17/19/19) | 7 | +36% |
| sitemap lessons | en | 44 (42/46/44) | 26 | 64 (65/59/64) | 26 | +45% |
| sitemap lessons | hi | 48 (50/47/48) | 26 | 61 (68/57/61) | 26 | +27% |

Found and fixed while measuring:

- **`core.addresses.resolve` loaded every child of each level** (4,022 page objects for `/about` with the volume
  seeds): CMS page reads took ~700 ms. It now loads only the children with the segment's slug plus a narrow
  English-version check (3 small queries per segment): 15–20 ms, within noise of the baseline.
- **The catalog repeated the one-row-per-course query in every facet count**: the public ids are now read once
  per request (`CatalogQuery.public_ids`); catalog page 1 went from +83 % to +37 % (en).

What remains is the two-way rule itself: every public read now checks for each item's other language (`lead`, an
anti-join; executes in < 0.3 ms, the rest is query building and round trips) and course trees are the union of
their versions. SQL execution is not the cost; Python query construction is. **Owner decision 2026-12-09:**
accepted and shipped ("Accept and ship"); SC-004 amended in `spec.md`. Pages are ISR-cached, so visitors mostly
don't wait for these reads; a later slice may cache the section lookups and share the lead ids per request.

## Guard demonstration (SC-003)

2026-12-09. The guard registers 49 public reads (`core/public_reads.py`), each run for an English-only and a
Hindi-only item in both reader languages (98 tests), plus three registry checks: every anonymous GET under
`/api/v1/` is a case or listed in `NOT_CONTENT` (12 explained entries), `NOT_CONTENT` has no stale entries, and
every concrete page type has one-language fixtures or is in `ALWAYS_BILINGUAL` (8, single section pages).
105 passed.

Demonstration: `qa.public.public_questions()` reverted locally to
`question_candidates().filter(locale__language_code="en")` (the pre-018d rule), then
`pytest core/tests/test_no_lost_content.py -k "question or qa_ or search or share_question"`:

```
AssertionError: questions_list: a question that exists only in 'hi' is missing for 'en' readers
AssertionError: questions_list: a question that exists only in 'hi' is missing for 'hi' readers
AssertionError: question_detail: a question that exists only in 'hi' is missing for 'en' readers
AssertionError: sitemap_questions: a question that exists only in 'hi' is missing for 'en' readers
AssertionError: question_card: a question that exists only in 'hi' is missing for 'hi' readers
AssertionError: engagement_question: a question that exists only in 'hi' is missing for 'en' readers
AssertionError: qa_highlights: a question that exists only in 'hi' is missing for 'hi' readers
AssertionError: search_questions: a question that exists only in 'hi' is missing for 'en' readers
AssertionError: similar_questions: a question that exists only in 'hi' is missing for 'hi' readers
AssertionError: search_preview: a question that exists only in 'hi' is missing for 'en' readers
AssertionError: share_question: a question that exists only in 'hi' is missing for 'hi' readers
… 24 failures: all 12 Question reads × both reader languages
```

Restored (`git diff qa/public.py` empty); the guard passes again.

## Preview per type (SC-002, SC-005)

- `cms/tests/test_preview_all_types.py` enumerates every page type Wagtail registers (14) and fails for a type
  without a factory or a preview builder. Each type's draft previews with its own `kind`, the draft title in the
  payload, `Cache-Control: no-store`, no like count and discussion closed. Unsaved new lesson and new Question,
  a draft lesson in a draft chapter of a draft course, and a chapter draft (its course, draft title in the
  curriculum) preview too. A failing builder answers 409 `preview_unavailable` with one `ERROR` log line (page id,
  type), never the exception text; a forged token still answers 404 `preview_expired`.
- Web: `tests/unit/cms-preview.test.tsx` (each `kind` → its view, with the banner and no islands; video pages in
  preview mode; expired vs unavailable). E2E `admin-preview.spec.ts` (lesson, course, Question, article drafts in
  their layouts, no Like or Share, `noindex`; a video lesson shows its poster only; an old link says "expired").
  Lesson preview visible in **596 ms** (budget 3 s).
- **No visual change from the view extraction** (T051/T054): `ui-shots` groups `learning`, `engage` and `blog`
  (the task's `courses`/`qa` names are `learning`/`engage` in `e2e/helpers/routes.ts`) before the extraction (CI
  stack built from the US1/US2 commit) and after, compared pixel by pixel (`.verify/ui-shots/018d-before|after`).
  Every page has the same layout; the differences are data from the seed change below: the course page's "Related
  courses" (the old sample course no longer reads as related to Algebra), the search dialog and results lists, and
  three catalog cards at 360 px.

## Production checks

2026-12-09, read-only (`sudo hc-apps status`; `sudo hc-apps manage shell -c` with selects only). Production runs
`v2026.12.08-2` (commit `c0123097`, before this slice); every service healthy, API health ok (one status call
answered "(failed)" and the next ok seconds later: a blip, no alert).

| Kind (live) | Items | Both languages | English only | Hindi only |
|---|---|---|---|---|
| Standard pages | 2 | 2 | 0 | 0 |
| Legal pages | 2 | 2 | 0 | 0 |
| Courses / lessons | 0 / 0 | – | – | – |
| Questions | 0 | – | – | – |
| Articles | 1 | 0 | 1 | 0 |

Addresses shared by different items across the two trees: **0**. Nothing in production is hidden today, and the
release adds no migration that changes content, so the deploy changes no live address.

## Tests

- `just verify --fast` (dev VM, 2026-12-09, after US4): API **2,273 passed**, 10 skipped (pytest, 104 min); web
  **59 files, 807 tests passed** (Vitest); ruff, mypy, ESLint, Prettier, typecheck, i18n, gate parity, migrations
  check, production build, contract (client regenerated, no drift). The timing fixes afterwards were checked with
  `courses/`, `core/` and the CMS path suites (all passed) and the wrap-up run below.
- New suites: `core/tests/test_languages.py`, `test_addresses.py`, `test_clash_forms.py`,
  `test_no_lost_content.py` (+ `public_reads.py`, `url_walk.py`, `language_fixtures.py`);
  `courses/tests/test_two_way.py`, `test_mixed_tree.py`; `qa/tests/test_two_way.py`; `search/tests/test_two_way.py`;
  `sharing/tests/test_sitemap_two_way.py`; `cms/tests/test_paths_two_way.py`, `test_preview_all_types.py`; web
  `tests/unit/cms-preview.test.tsx`; E2E `no-lost-content.spec.ts`, `admin-preview.spec.ts`.
- E2E from the host against the dev VM's CI stack (`desktop-chromium`, 2026-12-08, after US3): 122 passed, 1 failed
  (the search dialog's 1 s timing, about 1.18 s host → VM, also before the change; CI decides on GitHub).

## Constitution re-check (after implementation)

| Principle | Result |
|---|---|
| I. API-first | The rule lives in the API (`core.languages`, `core.addresses`); payloads say `content_locale`, the web only shows the notice and badge. OpenAPI regenerated (`PreviewPayload`, 409) |
| II. Vertical slices | specify → clarify (3 owner answers) → plan → tasks → analyze ×2 → implement (4 stories) → converge (no gaps) |
| III. Test-first | The guard runs every public read for both one-language items in both languages, and fails for an unregistered endpoint or page type; demonstrated on a revert (SC-003) |
| IV. Bilingual, structured | Content in either language is public for both readers, with the existing notice and badge; nothing is machine-translated |
| V. Premium, accessible, fast | Same components and wording; `lang` on fallback content. Reads cost 4–33 ms more on the dev VM: measured and accepted by the owner (SC-004 amended); budgets at CI |
| VI. Secure, private | Preview stays token-gated, `no-store`, noindex and without islands (no like/comment/progress); names unchanged (FR-020) |
| VII. Self-hosted | No new service, dependency or origin |
| VIII. Simplicity | No new table or migration: rows are chosen by `translation_key`, anchors are the first-created version |
| IX. Automate | `seed_courses --hindi-only [N]`, `seed_qa --hindi-only` (CI stack seeds them), `just language-load` |

## Quickstart results per story

| Story | Result |
|---|---|
| US1 Hindi-only page and course | ✅ `/hindi-sample` and `hindi-sample-course` open at `/` and `/hi` with the notice; listed in catalog, rows, sitemaps and search (API tests + E2E) |
| US2 Hindi-only Question | ✅ listed on `/answers` with the badge, opens in both languages, found by the search dialog (E2E) |
| US3 Preview every type | ✅ 14/14 types; lesson in a draft chapter of a draft course; never-saved page; expired link and 409 messages (API, unit, E2E) |
| US4 Guard | ✅ 105 guard tests; endpoint walk and page-type check; revert demonstration |

## Decisions taken while building

- The timing is a management command (`core/management/commands/language_timing.py`, recipe `just language-load`),
  the pattern of `blog_timing` and `workspace_timing`, instead of the `scripts/language-load.py` named in T002.
- The shown language is the existing `content_locale` field (already on `CmsPage`, `CourseDetail`, `LessonBody`,
  `QuestionDetail`, already used for `lang=`), added where missing, instead of a second field `language` with the
  same meaning (contracts/api.md § 1 updated).
- `own_tree_live` (research R1) is not built: every kind already states its own-tree rule explicitly (courses under a
  live courses section of their language, Questions under a live Answers section, CMS pages through the
  `resolve` walk over live versions), so no generic ancestor query is needed.
- The slug clash check lives in `core.slugs.SlugFromTitleMixin` (every page form uses it; it knows the parent of a
  new page and also steers the automatic slug away from a clash) rather than in each model's `clean()`.
- **Engagement and progress rows point at the item's anchor** (`core.languages.anchors`: its first-created version,
  live or not). data-model.md assumed likes, comments, bookmarks and progress were keyed by `translation_key`; they
  point at a page (`object_id`, `LessonProgress.lesson`), until now always the English source. A Hindi-first item's
  rows would sit on the Hindi page, and an English version published later would have looked at another page and
  lost them (caught by `courses/tests/test_two_way.py`). With the anchor, content made before 018d keeps pointing at
  its English page (nothing migrates), and a Hindi-first item stays on its Hindi page when English arrives. Deleting
  an anchor moves its rows to the next-oldest version (`engagement.signals`, `learning.signals`). Articles keep their
  own rule (first public version, ADR-0016). Course progress, My Learning, bookmarks, the learner counts and the
  workspace funnel read through the anchors; course trees for many courses come from `courses.public.course_trees`
  (three queries for any number of courses).
- The one-language demo samples (`seed_courses --hindi-only`) live in their own Hindi-only subject `kala` at level
  "intermediate", and the mixed-course sample is a new small course `mixed-sample` rather than a lesson added to
  `algebra-basics`, whose lesson order and counts other E2E specs check (quickstart § 1 updated).
- **The mixed-course sample has real text.** With "Mixed sample course / A course with one lesson written only in
  Hindi / Read, Practise, Check, Move on" the meaning search matched the nonsense query `qqxqqzz` at 0.834, just
  over `SEMANTIC_MIN` (0.83), and `search-palette.spec.ts` (nothing found offers browsing) failed. The sample is now
  "Drawing with colour" with real lesson text (slug `mixed-sample` unchanged); the thresholds stay as measured by
  `search-eval`. Seed text that real Learners never see can still move meaning search: write samples as real content.
- **Preview builders reuse the public builders with the draft** (`cms/preview_builders.py`). Course trees take the
  draft lesson or chapter, and its draft parents, through `courses.public.previewing_pages` (placed by tree path,
  replacing the stored row; public checks skipped for them only). Inline rows (resources, instructors, related
  courses, Question tags) are read from the page's own relations, so an unsaved draft's choices show and a page
  without a primary key doesn't break a query.
- **Views take the islands as props** (`components/*/views/*`): the route passes its like, share, save, progress and
  discussion islands; the preview passes none. No view imports an island, so the island guards needed no new entry.
- The admin preview E2E mints tokens as the preview button does (`create_page_preview`, like `cms-preview.spec.ts`)
  instead of clicking through Wagtail's preview panel; what is tested is the website's drawing of each type.
- Local E2E from the host: a scratch `docker` shim runs `docker compose exec` in the dev VM (path mapped to
  `/work/...`) so `manage()`-based specs run; the `mobile-webkit` project can't launch on the host and the SC-005
  search timing (1.18 s vs 1 s) misses through the host → VM hop both before and after this slice. Both run in CI.
