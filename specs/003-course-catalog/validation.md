# Validation Record: Course Structure & Catalog (Slice 003)

## Summary: success criteria (2026-11-03)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 slice acceptance | 3-chapter text course browsable, filterable, readable en/hi | `courses-author.spec.ts` (CI stack, 54 s): draft course with 3 chapters × 2 lessons + Hindi translation; an Admin (TOTP) publishes it in `/cms-admin/`; within 10 s it appears in `/courses?subject=mathematics&format=text&level=intermediate` and `/hi/courses?format=text`; every lesson read with Next in `/` and `/hi`. API level: `test_permissions.py::test_acceptance_us1_…` (Editor submits, Reviewer approves, 3 chapters, 7 lessons, Hindi) | ✅ |
| SC-002 authoring in < 30 min | quickstart walk-through | Admin form panels, workflow and translation verified by automation; the timed manual walk-through by the Maintainer is still to do | ⚠️ manual timing pending |
| SC-003 URL reproduces results | 100% of tested combinations | `test_catalog.py` (OR/AND, counts, sorts, paging, unknown values, en = hi); `courses-catalog.spec.ts`: filtered URL opened in a fresh context shows identical titles; no-JS form submit | ✅ |
| SC-004 catalog Lighthouse + budgets | ≥ 90; LCP ≤ 2.0 s; CLS ≤ 0.1; home JS ≤ 153,600 B | CI run 41628570083: `/courses` and `/hi/courses` passed the simulated gate (perf, a11y, BP ≥ 0.9); real-throttling LCP **1.44–1.46 s**, performance 0.98–1.0, CLS **0**, JS **153,546 B** (equal to the home page: the catalog ships no client component). Home `/` and `/hi`: JS 153,546 B (unchanged from slice 002), LCP 0.86–0.90 s. Course landing (advisory): LCP **0.86 s**, performance 0.99–1.0. One rerun of the `/hi` home leg: a slow runner (CPU benchmark 1566 vs ~2370) scored 0.79–0.89 simulated with identical page bytes | ✅ |
| SC-005 a11y | 0 serious/critical axe; landing/lesson ≥ 90 a11y | axe: catalog (en/hi, filtered), subject page, course landing (en/hi), lesson, path page, `/dev/blocks` (25 blocks × variants × 6 themes, en/hi × light/dark): **0 serious/critical** after one fix (block ids with spaces → invalid IDREFs; ids sanitised) | ✅ |
| SC-006 publish/unpublish ≤ 10 s | 100% of E2E runs | `courses-author.spec.ts`: published course visible and unpublished course 404 + gone from the catalog, each within the 10 s deadline | ✅ |
| SC-007 renamed URLs redirect in one hop | 100%, both languages | `test_redirects.py` (10 tests: lesson/course rename, chain A→B→C, move between chapters, move between courses, stale redirect removed, unpublished target, CMS page, subject/path, admin-only); `courses-redirects.spec.ts`: 308 in `/` and `/hi` | ✅ |
| SC-008 nothing private leaks | every endpoint | `test_course_api.py` (draft/unpublished/empty/missing), `test_lesson_api.py`, `test_paths_api.py` (draft paths, non-public courses), `test_documents.py` (draft-only references 404), downloads block drops non-public documents; Caddy refuses `/media/documents/*` | ✅ |

**Test totals:** API **527** pytest (courses: 80 incl. catalog, redirects, documents, seed; cms block tests +8; Ruff,
mypy, `makemigrations --check` clean; OpenAPI validates with `--fail-on-warn`); web **237** Vitest; Playwright **162 passed**
on the CI stack (`just verify`, 40 skipped by design: admin and content-changing flows run once on desktop Chromium).

## Constitution re-check (after implementation)
- **I:** every page reads `/api/v1/` through `@moc/api-client`; public rule, facets, totals, reading time, prev/next,
  carousel resolution, redirects and the document guard are backend rules.
- **II:** spec → clarify (2 answers) → plan → tasks → analyze → 6 stories, one commit each → polish.
- **III:** pytest first for structure, public rule, totals, catalog, permissions, redirects, documents; an acceptance test per story.
- **IV:** courses, chapters, lessons, subjects, tags, instructors, paths translatable with synchronised structure; blocks only; en/hi keys identical.
- **V:** server-rendered pages and blocks, ISR for landing/lesson/paths, cached data for catalog (justified deviation, plan
  Complexity Tracking); code token colours in the AA contrast test; Lighthouse gates on the catalog.
- **VI:** authoring behind the staff 2FA policy and role permissions (Instructors excluded); drafts never served; documents only for public content.
- **VII:** no new services. **VIII:** Wagtail pages/snippets/redirects/ReferenceIndex; MathML instead of KaTeX CSS. **IX:** `just seed-courses`, updated `new-cms-block` skill.

**PASS**, with SC-002's timed walk-through pending.

## Quickstart results
| Story | Check | Result |
|---|---|---|
| US1 | author 3-chapter course; Editor submits, Reviewer publishes; Hindi translation; totals | ✅ pytest + E2E |
| US2 | landing sections, curriculum, JSON-LD; reader Next/Previous across chapters, TOC, text size, Hindi, no-JS | ✅ E2E (desktop + mobile WebKit) + screenshots (light/dark, 360/1280 px) |
| US3 | rows; filters in URL; OR/AND; empty state; unknown values; subject pages; no-JS | ✅ E2E |
| US4 | `/paths`, stepper with notes, Start the path, paths on landing, Hindi | ✅ E2E |
| US5 | code (tokens, copy), math (MathML, invalid source), table, tabs (keyboard), downloads, image, carousel, path showcase in `/dev/blocks` | ✅ Vitest + E2E |
| US6 | rename → 308 old URL en/hi; admin-only redirects | ✅ pytest + E2E + dev stack |

## Known issues and decisions
- **Table rows are text** (one row per line, `|` between cells): wagtail-localize cannot translate `TypedTableBlock`.
- **Inline maths** is written `\( … \)` in rich text (no Draftail entity); the RichText block renders MathML on the server.
- **Course carousel is not on the seeded home**: it would be the first course data on the home page; add it in the
  admin once CI confirms the home JS budget (the block ships no client JS).
- **No skeleton loaders** on course routes: they are server-rendered/ISR with no client data fetching (same as 001/002).
- **Dev container dependencies:** new web packages need `just dev-up` (the dev web container keeps its own `node_modules`).
- **Hub Redis** had a corrupt AOF tail after an unclean shutdown; repaired with `redis-check-aof --fix` (108 bytes cut)
  after a backup to `C:\AI\all-in-one-database\backups\redis-aof-2026-11-03-140331.tgz`.
- Deviations from the plan, recorded in the contracts: lesson TOC computed when served (not stored); `LearningPath` without
  lock/preview mixins; tags as orderable `CourseTag` rows (wagtail-localize skips M2M); DRF `?format=` renderer override
  disabled (`format` is a catalog filter).

- **First PR CI run (catalog Lighthouse):** JS 154,564 B > 153,600 B and performance 0.69. Causes: the route-local
  `CatalogFilters` client component (~1 KB), and course covers returning 500 in the Lighthouse job (no media server
  there, so `/media/...` hit the CMS catch-all). Fixes: auto-apply became an inline script (the catalog ships the
  home page's JS); the Lighthouse job serves `/media/` (`MEDIA_ORIGIN` rewrite); the catch-all treats an API 400 as a
  404. The course-landing leg is advisory: it reports misses as warnings.

## CI
Local `just verify`: ci 609 s, e2e 242 s. PR #17 CI (run 41628570083): 9 jobs green; E2E 14 min 19 s is the longest job; Lighthouse legs 3.5–4 min each in parallel.
