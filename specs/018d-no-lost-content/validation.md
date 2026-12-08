# Validation Record: No lost content (Slice 018d)

## Summary: success criteria

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 one-language items reachable and listed | 100 % of kinds, both directions | | ⬜ |
| SC-002 preview for every page type | 14 / 14 types | | ⬜ |
| SC-003 a public read without the fallback fails | demonstrated once | | ⬜ |
| SC-004 no slower reads | within 10 % of `main` (§ Timings) | | ⬜ |
| SC-005 lesson preview | < 3 s | | ⬜ |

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

## Guard demonstration (SC-003)

## Preview per type (SC-002, SC-005)

## Production checks

## Tests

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
