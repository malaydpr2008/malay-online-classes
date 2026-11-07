# Validation Record: Engagement (Slice 006)

## Summary: success criteria (2026-11-05)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 threshold | No count at 24 on any surface; 25 shown at 25 | `test_likes.py`: 24 → `null`, 25 → number on summary, like response, cards and details; threshold change followed. `engagement-likes.spec.ts`: page and card. Cards refresh within 300 s (`CMS_REVALIDATE_SECONDS`), inside the 1 hour allowed | ✅ |
| SC-002 reading without an account | All three page types, both languages | `engagement-comments.spec.ts`: course in en and hi, lesson, masterclass, as a Visitor, on Chromium and mobile WebKit | ✅ |
| SC-003 queue | Within 5 s; hidden on next load | The report and the queue use the same database rows, so it is immediate. `engagement-moderation.spec.ts` goes report → Reviewer's queue → approve in a real browser | ✅ |
| SC-004 post in under 30 s | On a mid-range phone | Machine time 1.6 s (Pixel 7 profile, 4G, CPU ×4, production image). A person's reading and typing come on top. Not measured with people or on a physical phone | ✅ |
| SC-005 profanity | 100% of the flagged set, none of the harmless set | `test_profanity.py`: English, Devanagari, romanised Hindi, capitals, spacing, symbols, repeats, invisible characters. Harmless set includes "class", "assess", "Scunthorpe" and "गांडीव" | ✅ |
| SC-006 budgets | Home and catalog within budgets; no regression elsewhere | On CI: home and catalog JS **152,626 B** of 153,600 B, LCP **723–1,179 ms**, CLS at most 0.001 (§ CI) | ✅ |
| SC-007 first page at 1,000 comments | Within 1 s on 4G | **920 ms** median of 5 (4G, production image, jump straight to the section, the worst case). With an added CPU ×4 slowdown: **1,136 ms**, over the target. API alone: about 44 ms, 8 KB | ✅ on 4G, ⚠️ on a slow CPU |
| SC-008 email within 2 min | When mail is healthy | `engagement-instructor.spec.ts` found it in Mailpit within its 15 s wait. `test_notify.py` covers once-only, language, self, held and broker failure | ✅ |

**Test totals:** API **953** pytest, of which 181 are `engagement`. Web **343** Vitest. E2E **289 passed, 0 failed, 67 skipped** on the production image, Chromium and mobile WebKit, `--workers=2`. The skips are existing by design (staff flows run once, in desktop Chromium; WebKit builds without H.264 skip playback). Lint, types, i18n, migrations and client drift are clean.

## Constitution re-check (after implementation)

| Principle | Result |
|---|---|
| I. API-first | Every learner and instructor capability is an endpoint in OpenAPI, called through the generated client. The threshold, edit window and permissions are the server's; `like_threshold` left the public API. No shell script changes |
| II. Vertical slices | Spec → clarify → plan → tasks → analyze → implement → converge. Clarify asked the owner four questions. Analyze and converge were done by reading the artifacts against the code |
| III. Test-first | Domain rules tested with the code. Every story has API and E2E tests |
| IV. Bilingual, structured | All new strings and the email in en + hi (`just i18n-check`). Comments are plain text |
| V. Premium, accessible, fast | Tokens only, axe clean for Visitor, Learner and the report dialog, budgets held locally |
| VI. Secure and private | Comment responses are allow-listed dicts: no full name, email, phone or photo. Staff actions need 2FA and are audit-logged without comment text. Export and purge cover the new records |
| VII. Self-hosted | No new service; one Celery task on the existing queue |
| VIII. Simplicity | Counts are derived, the word list is one text field, no new dependencies |
| IX. Automate | `just seed-engagement`; `lcp-compare` gains course and lesson pages |

**PASS** on the backup gate, as constitution 1.2.0 allows while Actions can't run. CI on `main` confirmed it on 2026-11-08: see § CI.

## Quickstart results

| Scenarios | Result |
|---|---|
| 1 Threshold | Automated (`engagement-likes`, `test_likes.py`) |
| 2–3 Reading, writing | Automated (`engagement-comments`, `test_comments_read.py`, `test_comments_write.py`) |
| 4 Rate limit | Automated (`engagement-comments`: sixth post refused, text kept) |
| 5–6 Reporting, listed words | Automated (`engagement-moderation`, `test_queue.py`, `test_reports.py`) |
| 7 Instructor | Automated (`engagement-instructor`, `test_instructor.py`, `test_notify.py`) |

Screens were reviewed by screenshot: desktop and 360 px, English and Hindi, light and dark, the Learner's form and the report dialog. Not checked on physical phones.

## Known issues and decisions

- **Hindi strings** are reviewed by screenshot only; a native reader's review is still worthwhile. So is the starter word list, especially its Hindi entries and what it should add.
- **Profanity matching catches common tricks, not all.** Unusual spellings pass until added to the list, and "sh!t" isn't caught because "!" isn't treated as a letter. Reports are the backstop.
- **A held comment waits for a moderator with no alert**, apart from the count in the admin menu. Instructors can't release held comments.
- **Deactivating an account hides its comments**, as intended for an abuser and for the deletion grace period.
- **Discussions aren't indexed or readable without JavaScript** (ADR-0011).
- **`like_threshold`:** slice 002 had reserved it with the wrong meaning and default. An unchanged 10 moves to 25 by migration; another value is kept.
- **Bugs the full gate caught, all fixed:** the sign-in link's contrast was 2.05:1 (axe on the lesson page; a Visitor check now covers the discussion), its tap size was 20 px, and the name notice read "Priya S..". SC-007 first measured 1,487 ms; the comments fetch now starts alongside the code download.
- **Comment `__str__`** is the audit log's label, so it never holds text (`test_queue.py` checks).
- **Instructor email volume:** one per visible comment, with no digest, by decision. Worth watching on a popular course.

## CI

**This slice merged on the backup gate, not CI** (constitution 1.2.0). On PR #23, run `42039002594`, every job stopped in about 2 s with 0 steps, and the annotation reads "The job was not started because recent account payments have failed or your spending limit needs to be increased". No test ran on Actions, and none failed.

**Local gate for the final code (`7de5b3b`):** `just verify` all passed: API 953, web 343, lint, types, i18n, build, migrations, client drift. Full E2E on the production image, `--workers=2`: **289 passed, 0 failed, 67 skipped**.

**`just lcp-compare main`, real throttling, median of 3, on this one PC.** Windows numbers don't match CI's; read the difference, and gaps under 400 ms are noise:

| Page | LCP `main` | LCP this branch | Scripts `main` | Scripts this branch |
|---|---|---|---|---|
| `/` | 1,426 ms | 1,400 ms | 152,589 B | 152,589 B |
| `/hi` | 1,960 ms | 1,888 ms | 152,589 B | 152,589 B |
| `/courses` | 1,522 ms | 1,534 ms | 152,589 B | 152,589 B |
| `/hi/courses` | 1,746 ms | 1,745 ms | 152,589 B | 152,589 B |
| `/courses/algebra-basics` | 1,451 ms | 1,424 ms | 158,838 B | 160,692 B |
| `/courses/algebra-basics/what-is-a-variable` | 1,374 ms | 1,337 ms | 180,158 B | 183,786 B |

The course page gains 1.9 KB and the lesson 3.6 KB (like button, loader). The discussion's own code isn't counted: it arrives when the section nears the screen.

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
