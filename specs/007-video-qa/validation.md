# Validation Record: Video Q&A (Slice 007)

## Summary: success criteria (2026-11-08)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| Roadmap: the admin publishes a question with a video answer | Works end to end | `test_publish.py`: publish with a ready video; refused while processing, failed or missing; Editor goes to review; unpublish → 404. `qa-suggestion.spec.ts`: an Admin publishes in `/cms-admin/` and the page plays | ✅ |
| Roadmap: a user's suggestion flows through the queue | Works end to end | `qa-suggestion.spec.ts`: Learner asks → Admin accepts → "Create Question" → publish → Learner sees Answered with the link, "Asked by Priya S." and the email; decline and withdraw paths too. `test_queue.py`, `test_answered.py` | ✅ |
| SC-001 Editor creates a Question in under 5 minutes | With an existing video | "Create Question" prefills title, question and subject; the editor adds the video and publishes. Not timed with a person | ✅ by design, not timed |
| SC-002 suggestion to Answered with no developer help | Admin and site only | Covered by the E2E above. The test sets the video through `manage.py shell` only because the Wagtail chooser modal is brittle to automate; an editor uses the chooser | ✅ |
| SC-003 budgets | LCP ≤ 2.0 s, CLS ≤ 0.1; home JS ≤ 150 KB with block 8 | `/answers` and every card are server markup (no client JS for browsing); block 8 is a server component (`qa.test.tsx`, ESLint). CI gains an `/answers` Lighthouse leg (gated) and a Question page leg (advisory). CI: `/answers` 752 ms, home 769 ms, scripts unchanged at 152,626 B, CLS 0 (§ CI) | ✅ |
| SC-004 filter or search 2,000 Questions in under 1 s | On 4G | API on the dev stack (runserver, DEBUG, Docker on Windows) with 2,030 Questions, median of 5: list 265 ms, subject + topic 262 ms, most liked 270 ms, one-word search 292 ms, two-word Hindi-locale search 345 ms (was 623 ms before loading only the shown cards), detail 246 ms | ✅ |
| SC-005 a suggestion in under 1 minute | From "Ask a question" | One title field is required; the rest is optional. Not timed with a person | ✅ by design, not timed |
| SC-006 every slice 006 like and comment rule on a Question | Same rules | `test_engagement.py` (threshold 24/25 on page and card, comment, reply, report, closed comments, shared across languages, delete cleanup, no instructor email); `qa-engagement.spec.ts` (comment in en and hi, report reaches the queue labelled "Question:", like persists) | ✅ |

**Test totals:** API **1,029** pytest (953 before this slice). Web **350** Vitest. E2E on the production image (`just e2e-ci`, `--workers=2`): **303 passed, 73 skipped, 2 failed**, then both failures re-run 3 times each: **33 passed, 0 failed** (§ Known issues). Lint, types, i18n, migrations, build and client drift are clean (`just verify` ci step: PASS).

## Constitution re-check (after implementation)

| Principle | Result |
|---|---|
| I. API-first | Every Visitor and Learner capability is an endpoint in OpenAPI, called through the generated client. The video rule, states, limits, duplicates, credit name ("Priya S.", sent as `your_name`) and the like threshold are the server's |
| II. Vertical slices | Spec → clarify (4 questions to the owner) → plan → tasks → analyze → implement → converge |
| III. Test-first | States, permissions, credit, publish gate, search, limits tested with the code; every story has API and E2E tests |
| IV. Bilingual, structured | Questions translate through wagtail-localize; the written answer uses the lesson block set; all new strings and the email in en + hi (`just i18n-check`) |
| V. Premium, accessible, fast | Tokens only; axe (WCAG A/AA, serious) clean on the Question page in both themes, the list and My questions; the list renders without client JS |
| VI. Secure and private | Staff work behind the admin's 2FA policy; queue decisions are audit-logged without the learner's text; credit only with consent; another learner's suggestion answers 404; export (format 4) and purge covered |
| VII. Self-hosted | No new service; one Celery task on the existing queue |
| VIII. Simplicity | Pages instead of a custom workflow; PostgreSQL full-text search without a new index; reuse of slice 006 engagement, the 004 player and the 003 block pattern; no new dependencies |
| IX. Automate | `just seed-qa`; CI and `lcp-compare` gain `/answers` and a Question page |

## Quickstart results

| Scenario | Result |
|---|---|
| 1 Publish a video answer | Automated (`qa-suggestion`, `qa-browse`, `test_publish.py`); checked by screenshot in en and hi |
| 2–3 Suggestion flow, decline | Automated (`qa-suggestion`, `test_queue.py`, `test_answered.py`) |
| 4 Browse | Automated (`qa-browse`, `test_list.py`) |
| 5 Engagement | Automated (`qa-engagement`, `test_engagement.py`) |
| 6 Block 8 | Automated (`test_blocks_007.py`, `qa.test.tsx`, `cms-home.spec.ts`); seen on the dev home in en and hi |
| 7 Limits | Automated (`test_suggestions.py`: fourth in a day refused) |

Screens were reviewed by screenshot: `/answers` (desktop, Hindi at 390 px), a Question page (desktop and mobile), the Visitor's ask page, and block 8 on the home page. The signed-in form and My questions were checked by E2E and axe, not by screenshot. Not checked on physical phones.

## Known issues and decisions

- **Search is word search only** (clarification Q1): no typo tolerance, no stemming ("fraction" doesn't find "fractions" unless typed as a prefix of it), no meaning-based related questions. Slice 010 replaces `qa.selectors.search_ranks`.
- **Admin preview of a Question** shows "preview expired": the website's preview route renders CMS pages only. Course pages have the same limitation today.
- **Accessibility finding outside this slice:** axe's `label-content-name-mismatch` flags the header's account button (label "Account menu", visible text the initials). WCAG 2.5.3 asks the visible text to be part of the name. Not changed here; worth a small shell fix.
- **Flaky existing tests found while verifying:** `courses/tests/test_paths_api.py` ordered path steps without a tie-break (fixed in the API: steps order by `sort_order`, then creation); `staff-2fa.spec.ts` failed once and passed 3 times on rerun (TOTP timing).
- **Bugs the gate caught, all fixed:** facet counts were 1 per Question (Wagtail's default page order leaked into GROUP BY); a renamed Question had no redirect (convergence); the "Answered" pill colour pair wasn't contrast-checked.
- **Hindi strings** are a first draft checked by screenshot; a native reader's review is still worthwhile.
- **Suggestions have no notification to staff** apart from the count in the admin menu.

## CI

**CI confirmed, 2026-11-08.** Run `42466883489` on PR #28 at `55a0ba5`: all 14 jobs passed on the self-hosted runner `dev-pc`. API 1,029 tests. E2E 314 passed, 64 skipped by design, 0 flaky.

| Page | LCP, median of 3 | Limit | Scripts | Layout shift |
|---|---|---|---|---|
| `/` | 769 ms | 2,000 ms | 152,626 B | 0 |
| `/hi` | 821 ms | 2,000 ms | 152,626 B | 0 |
| `/courses` | 1,187 ms | 2,000 ms | 152,626 B | 0 |
| `/hi/courses` | 1,178 ms | 2,000 ms | 152,626 B | 0 |
| `/answers` (new) | 752 ms | 2,000 ms | 152,626 B | 0 |
| `/answers/demo-q01` (new) | 1,247 ms | advisory | 175,305 B | 0 |
| `/courses/algebra-basics` | 740 ms | advisory | 160,729 B | 0 |
| `/masterclass/thinking-with-shapes` | 1,242 ms | advisory | 175,672 B | 0 |
| `/courses/shapes-on-video/shapes-video` | 1,245 ms | advisory | 184,492 B | 0.121 |

**SC-003 ✅.** Home scripts are byte-for-byte the same as after slice 006 (152,626 B): block 8 adds no JavaScript. `/answers` ships the same scripts as the catalog. The Question page is in line with the masterclass page, which uses the same player.

**Getting there took three runs:**

- Run `42459688585` failed in about 20 s on every job with service containers: the database hub's Postgres and Redis on this PC hold ports 5432 and 6379, and WSL shares them. CI services now publish 15432 and 16379 (`2b3e976`).
- Run `42460242841`: everything passed except `/hi/courses`. First, a pnpm cache download from GitHub stalled at 70 % and the job timed out; the rerun then failed the LCP gate at 2,019 ms. The other two loads took 1,187 and 1,182 ms. Cause: lhci started a new web server for each batch of three loads, and the first render on a cold server put the catalog's image preload after `<head>`, so the cover image started after the fonts. Lighthouse CI's "median run" is chosen by first paint and interactive time, not LCP, so it picked that slow load. CI now starts one server, warms the page, and measures that (`55a0ba5`). This is also the "first of three loads is slower" left unexplained in slice 006's record. After the fix the first catalog loads are 1,195 and 1,185 ms.

**Follow-up, not from this slice:** on the video lesson, 2 of 3 mobile loads shift the layout by 0.121 when `#lesson-tabs` enhances (four tabs since slice 006's discussion tab). The leg is advisory, so it didn't block; it is over the 0.1 target and worth a fix.
