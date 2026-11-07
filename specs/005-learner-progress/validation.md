# Validation Record: Learner Progress (Slice 005)

## Summary: success criteria (2026-11-05)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 resume across devices | Within 15 s, self-hosted and YouTube, 100% of automated checks | `progress-resume.spec.ts` (separate browser contexts: YouTube stub, article, `?t=` wins, Start over, completed restarts) and `video-player.spec.ts` (real HLS in Chrome): all pass in Chromium and mobile WebKit where the browser can play the video | ✅ |
| SC-002 anonymous merge | No loss across sign-up, overlapping sign-in, repeat, interruption | `progress-merge.spec.ts`: sign-up, mocked social, interrupted then retried, unusable data dropped. `test_merge.py`: overlap rules, repeat changes nothing, 500 cap, bad entries skipped | ✅ |
| SC-003 completion thresholds | 89% no, 90% yes, for all kinds and both languages | `test_completion.py`: video 89/90, article 94/95, resource never automatic, undo, sticky date, en/hi one record. `progress-complete.spec.ts` end to end | ✅ |
| SC-004 budgets | Home JS ≤ 150 KB, LCP ≤ 2.0 s, CLS ≤ 0.1; signed-in row CLS ≤ 0.1 | Signed-in row: **CLS 0.0005**, first and returning visit (`progress-learning.spec.ts`). On CI: home and catalog JS **152,626 B**, LCP **723–1,179 ms**, CLS at most 0.001: see § CI | ✅ |
| SC-005 report rate | At most one per 15 s | Vitest fake timers over 60 s of playback; E2E over 17 s with a running clock: at most 2 requests (first play + one tick) | ✅ |
| SC-006 200 concurrent viewers | Page times intact | **Dev PC, production image:** 200 viewers, 5 min, 3,995 reports at **13.3/s, all 200**, report p50 28 ms, p95 37 ms. Under load p95: home 18 ms, catalog 53 ms, course 41 ms. The "idle" sample ran first on cold caches, so it shows no degradation rather than a fair baseline. Load generator on the same machine. Home-server timing belongs to slice 014 | ⚠️ server timing pending (slice 014) |
| SC-007 accessibility | 0 serious or critical, both themes and languages | axe (WCAG tags, as `account-a11y.spec.ts`): My Learning, lesson footer and countdown, Save control | ✅ |
| SC-008 export and purge | Present in export; nothing left after purge | `test_export.py`: both sections, unpublished content included, user deletion leaves no rows | ✅ |

**Test totals:** API **772** pytest (`learning`: report, completion, merge, derivation, lists, counts, bookmarks, export, permissions). Web **340** Vitest (reporter, device store, resume rule, shell script including a check of its API paths against `schema.yml`). E2E: full suite on the CI stack, Chromium and mobile WebKit.

**CI budgets:** confirmed on `main` on 2026-11-08: see § CI.

## Constitution re-check (after implementation)

| Principle | Result |
|---|---|
| I. API-first | Every capability is an endpoint in OpenAPI. The web uses the generated client, with the two exceptions added in constitution 1.1.0: the inline shell script (paths tested against the schema) and the Visitor's display-only rule mirror. Rules are in `learning.services`; `auto_complete_at` comes from the API |
| II. Vertical slices | Spec → clarify → plan → tasks → analyze → implement → converge |
| III. Test-first | Domain rules tested with the code. Every story has API and E2E tests |
| IV. Bilingual, structured | All new strings en + hi (`just i18n-check`). Block #34 has one component |
| V. Premium, accessible, fast | Tokens only, axe clean, budgets in CI |
| VI. Secure and private | Own data only. Nothing about Visitors reaches the server. Export and purge cover the new records. No per-learner staff view. Seeded privacy notice describes on-device progress |
| VII. Self-hosted | No new service; one daily beat task |
| VIII. Simplicity | Direct database writes, no new dependencies, count stored on the existing page model |
| IX. Automate | `just progress-load` |

**PASS**, with the home-server timing (SC-006, slice 014) open. This slice merged on local checks with the owner's waiver, and CI on `main` confirmed it on 2026-11-08: see § CI.

## Quickstart results

| Scenarios | Result |
|---|---|
| 1–7 resume, thresholds, undo, countdown, language switch | Automated (`progress-resume`, `progress-complete`, `video-player`) |
| 8–11 Visitor, merge, overlap, interruption | Automated (`progress-merge`, `test_merge.py`) |
| 12, 14 My Learning, rows, rings, unpublish and return | Automated (`progress-learning`, `test_learning_lists.py`) |
| 13 Save, including a Visitor's round trip | Automated (`progress-save`, `test_bookmarks.py`) |
| 15 Most watched | Automated (`test_counts.py`, `progress-learning`) |
| 16 Export and purge | Automated (`test_export.py`) |

Screens were reviewed by screenshot on desktop and phone sizes, English and Hindi: lesson, course, home, catalog, My Learning, a Visitor's note. Not checked on physical phones.

## Known issues and decisions

- **Shell script size:** grew by **2,667 B minified** (3,841 → 6,508), about 1.9 KB gzipped, against a plan target of 2.5 KB. A 107 B miss, accepted: it is in every page's HTML but outside the JS budget. New personal features should go on route-local pages (ADR-0010).
- **Existing home pages** don't get block #34 automatically. Editors add it, or `just seed-cms --force` resets the page (this also discards edits). The dev database still needs one of these to show the row.
- **Most watched** counts refresh daily, so a new deployment orders by Recommended until the first run.
- **Seeking counts as watching,** by decision. Percent is position over duration.
- **A Visitor's pending Save** is lost if email verification finishes in another tab. They can press Save again.
- **Hindi strings** are reviewed by screenshot only; a native reader's review is still worthwhile.
- **Fixed along the way:** the mobile catalog was 928 px wide on a 360 px phone (existing bug, a grid column without a minimum width), and a flaky timing test in `cms/tests/test_revalidate.py`. CI's sign-up limit was raised (CI settings only), because E2E sign-ups outgrew 20 per hour from one IP.
- **API test time:** 19–22 min on this PC, 7–10 min on CI (limit 20 min).
- **Quick Save presses** could reach the server out of order, leaving the button and the server in disagreement. A local E2E run caught it; saves now go out one at a time, with a unit test.
- **Avatar button:** axe's experimental `label-content-name-mismatch` flags the signed-in header button (visible initials, label "Account menu"). Existing since slice 001 and outside the WCAG tags the project checks; left for a later review.

## CI

**This slice merged on local checks, not green CI.** GitHub stopped starting Actions jobs on 2026-11-05 ("recent account payments have failed or your spending limit needs to be increased"). The owner can't pay at the moment and approved merging on local checks for now (2026-11-05).

| Commit | CI result |
|---|---|
| `4e471a1` | API, web, contract, E2E, and 4 of 6 Lighthouse legs passed. Catalog script budget failed (158,854 B) |
| `db1f927` (cards don't prefetch) | API, web, contract, E2E, course, home and video lesson legs passed. Script budget fixed: **152,626 B** of 153,600 B on home and catalog. Catalog real-throttling LCP failed (2,075 and 2,102 ms; limit 2,000). Hindi home scored 0.89 (limit 0.90). Masterclass stopped at the job's 15 min limit, without a report |
| `55cd2f0`, `3c59b87` (session after page load; Save order) | **Never ran on CI** (billing) |

**Local gate for the final code:** API 772 and web 340 tests passed, lint and types clean. Full E2E on the production image, Chromium and mobile WebKit, `--workers=2`: **260 passed, 0 failed, 62 skipped** (skips are browser-specific by design). At the default 8 workers, the same suite gave 2–5 unrelated timeouts: the 2-worker API can't keep up, and the run passes at CI-like concurrency.

**LCP on this PC, real throttling, median of 3 (ms).** Compared on one machine, because Windows numbers don't match CI's:

| Page | `main` | Before fix | After fix | `main` again |
|---|---|---|---|---|
| `/courses` | 2,695 | 1,965 | **1,571** | 2,715 |
| `/hi/courses` | 1,978 | 2,016 | **1,965** | 1,563 |
| `/` | 1,571 | 1,572 | **1,556** | 1,293 |

The fix helps the English catalog, and nothing is worse than `main`. Results jump in steps, even on `main`. `/hi/courses` is close to the limit and is the likeliest leg to fail on Linux. On CI, `main`'s own `catalog-hi` failed at 2,072 ms before this slice.

**CI confirmed, 2026-11-08.** Run `42401746982` on `main` at `44fb22e`: all 12 jobs passed on the self-hosted runner `dev-pc`. API 953 tests. E2E 298 passed, 58 skipped by design, 0 flaky.

| Page | LCP, median of 3 | Limit | Scripts | Layout shift |
|---|---|---|---|---|
| `/` | 723 ms | 2,000 ms | 152,626 B | 0.001 |
| `/hi` | 735 ms | 2,000 ms | 152,626 B | 0 |
| `/courses` | 1,178 ms | 2,000 ms | 152,626 B | 0 |
| `/hi/courses` | 1,179 ms | 2,000 ms | 152,626 B | 0 |
| `/courses/algebra-basics` | 711 ms | advisory | 160,729 B | 0 |
| `/masterclass/thinking-with-shapes` | 1,233 ms | advisory | 175,696 B | 0 |
| `/courses/shapes-on-video/shapes-video` | 1,235 ms | advisory | 184,519 B | 0 |

The catalog needed a fix first. Run `42385201098` failed `/hi/courses` at 2,063 ms, so PR #25 preloads priority images and stops preloading Inter. Advisory pages are still over the 153,600 B script target. On both catalog pages the first of three loads is slower (2,011 ms and 1,929 ms), which the median hides. The cause isn't known yet.

**Workflow change:** E2E and Lighthouse now run only for a PR labelled `full-ci` or a manual run. A push costs about 12 min of Actions instead of over an hour.
