# Research: Learner Progress (Slice 005)

Format: Decision / Rationale / Alternatives. Findings marked **(measured)** or **(code)** were checked in the repository on 2026-11-05.

## R1. Personal data on cached pages: where the code runs

**Decision:** Split by page weight.
- Home, catalog and every page with course cards: the existing shell script (`components/shell/enhance-script.ts`) does the personal work (session, rings, "Continue learning", merge). No new client component in the shared shell or in blocks.
- Course landing, lesson, masterclass, path and My Learning: route-local client components in `components/progress/`, which never reach the home bundle.

**Rationale:** the home page is at **152,639 B of 153,600 B (measured, 004 CI)**: 961 B left. Next bundles any client component of the CMS route into its entry chunk, even via `dynamic()` (002 R16, CLAUDE.md), and the shell script ships as HTML outside the JS budget.

**Alternatives:** a client `ContinueLearning` component (breaks the budget); server rendering personal data (ends ISR for the public pages, breaks FR-014).

## R2. Knowing who is signed in, without a second request

**Decision:** Move the `GET /api/v1/me/session/` call from `AccountMenu`'s effect into the shell script, exposed as a promise `window.mocSession`. `AccountMenu` and route-local components read that promise.

**Rationale:** one request per page load instead of one per consumer; no extra request for Visitors, whose home page does no further personal work; `AccountMenu` gets smaller, not bigger. Sign-in and sign-out already do a full page load (`window.location.assign`, **code:** `auth/forms.tsx:47`, `auth/social.tsx:179`, `AccountMenu.tsx:43`), so one fetch per load stays correct.

**Alternatives:** a non-HttpOnly "signed-in" hint cookie (another thing to keep true across session expiry); each consumer fetching for itself (duplicate requests).

## R3. Identity of a lesson and course

**Decision:** Public API responses gain `key` (the page's `translation_key` UUID) on lessons and courses. Clients always refer to content by key. `LessonProgress.lesson` is a foreign key to the English source `LessonPage`, with `CASCADE` delete. The course is derived from the lesson's tree path at read time, never stored.

**Rationale:** all language versions share one key (US2 scenario 6). Keys survive renames and moves, which slugs don't (ADR-0008). Deriving the course means a lesson moved between courses counts in the right one, with no sync code. Deleting a page removes its progress; unpublishing keeps it, as FR-020 requires.

**Alternatives:** storing `translation_key` with no FK (orphans, no join for path prefix); a stored `course` FK (needs move signals).

## R4. Write path at 200 concurrent viewers

**Decision:** Direct database write, per the 2026-11-05 clarification: `SELECT … FOR UPDATE` plus insert-with-retry on the unique `(user, lesson)` constraint, in one short transaction. The "is this lesson public?" check is cached for 60 s per key. Throttle scope `progress_write` at 60/min per user. `CONN_MAX_AGE` is checked during load test (R12).

**Rationale:** 200 viewers ÷ 15 s ≈ 13 writes/s, well within one Postgres on the target machine. Row locks make concurrent tabs safe. Normal playback is about 4–8 requests/min per tab, so throttling never touches it. Boring technology (constitution VIII).

**Alternatives:** a Redis write buffer (rejected in clarification); raw `INSERT … ON CONFLICT` with `GREATEST` (faster, but rules move into SQL and two code paths are needed for completion).

## R5. Who computes percentage and completion

**Decision:** The server. For video lessons it computes percent from `position / video.duration_seconds`, ignoring the client's number. Every playable video has a stored duration (**code:** check constraint `video_youtube_needs_duration` for YouTube, processing for self-hosted), so the client's number is only a fallback for a zero duration. Article depth comes from the client, as only the browser can measure it. Automatic completion is decided from the current report (FR-004). Lesson API responses carry `auto_complete_at` (90, 95 or null), so no client hard-codes a threshold (constitution I).

**Rationale:** the rule lives once, the mobile app gets it for free, and the Visitor's device mirror reads the same number from the API.

**Alternatives:** thresholds duplicated in TS (they drift).

## R6. Anonymous progress and merge

**Decision:** localStorage key `moc-progress`, JSON `{v:1, lessons:{[lessonKey]:{course, position, percent, completed_at, touched_at}}}`, 500 entries, oldest dropped first. The merge runs in the shell script: when `mocSession` resolves to a user and the key is non-empty, it POSTs to `/api/v1/me/progress/merge/`, and removes the key on a 2xx response, or on a 400 (the data itself is unusable, so retrying can never succeed). Other failures keep it for the next page. Signed-in sessions write only to the API, never to the key.

**Rationale:** running at page load is the single point every sign-in method passes through, including social redirects and verify-email flows, and gives retry for free: an interrupted merge reruns on the next page. Merge rules are monotonic (completion wins, max percent, newest position), so repeats change nothing (FR-017).

**Tampering:** a client-sent `completed_at` is accepted for any kind, because Mark complete is legal on every lesson and it only affects that person's own record. Timestamps are clamped to now. Entries are validated individually and at most 500 are read.

**Alternatives:** an allauth `user_logged_in` signal (the server can't see localStorage); merge in a React effect (would need to run on every route, hitting the budget).

## R7. Reporting from the player and reader

**Decision:** `LessonTracker` (route-local client component, mounted only on lesson and masterclass pages) listens to window events. `Player` gains one new event, `moc:video-state` `{state, time, duration}`, next to the existing `moc:video-time`. The tracker sends every 15 s while playing and on pause, end, `visibilitychange: hidden` and `pagehide`. The last send uses `fetch(..., {keepalive: true})`. Failures keep only the newest value and retry on the next tick or on `online`.

**Rationale:** the player stays unaware of progress (004 R8 pattern). Trailers and blocks play in `/embed/video` iframes, whose events never reach the parent window, so they can't report (Edge Cases). `keepalive` allows the CSRF header, which `sendBeacon` can't; `visibilitychange` is the only reliable signal on mobile app-switching.

**Alternatives:** `sendBeacon` (no custom headers, so CSRF would need exempting); progress logic in `Player` (couples it and leaks into embeds).

## R8. Resume UI

**Decision:** The tracker dispatches `moc:video-resume {time}`. `VideoStage` keeps its poster facade and passes the time as the player's existing `start` prop when pressed, so nothing loads early. A "Resuming from mm:ss · Start over" line sits in a slot of reserved height under the player. `?t=` always wins. Articles get a notice with a "Continue reading" button instead of an automatic scroll, which would fight the reader's own scrolling and anchor links.

**Next-lesson countdown:** `NextCountdown` listens for `ended`, runs 5 s with `aria-live="polite"` and Cancel, and the visual ring is disabled under `prefers-reduced-motion`. Autoplay on the next page is attempted using a `sessionStorage` flag and falls back to the poster if the browser blocks it.

## R9. "Continue learning" row without layout shift

**Decision:** New server-only CMS block **#34 Continue learning** (via `/new-cms-block`), holding a `hidden` section with `data-enhance="continue-learning"` and a `<template>` for one card with localized labels. The catalog renders the same server component when unfiltered. The shell script fills and reveals it. After a non-empty response the script stores the hint `moc-continue=1`; before first paint, a hint makes an injected style reserve the row's height. An empty response clears the hint and collapses the space.

**Rationale:** Visitors have no hint and pay nothing (CLS 0, Lighthouse measures this case). A returning Learner gets space reserved; only their very first row can shift, once. As a block, editors can position it, as `docs/05` § Home expects.

**Alternatives:** fixed reserved space (blank gap for every Visitor); putting the row below the fold (contradicts `docs/05`).

## R10. Progress rings and ticks

**Decision:**
- Cards: `CourseCard` adds `data-course-key` and `data-progress-label="{percent}% complete"` (translated). For a signed-in user, the shell script collects keys, calls `GET /me/progress/courses/?keys=` (max 48 per call) and adds an absolutely positioned CSS `conic-gradient` ring on the cover. No layout impact, no icon library.
- Curriculum: `LessonRow` adds `data-lesson-key` and a fixed-size tick slot with a hidden "Completed" text. `CourseProgressLayer` (route-local) sets `data-done` on rows; CSS shows the tick.

**Rationale:** the pages stay server-rendered and identical for all (FR-014); nothing moves. Course-card HTML grows by two attributes, and home JS by nothing.

## R11. "Most watched"

**Decision:** New non-editable `CoursePage.learners_started` column, written by the daily Celery beat task `learning.refresh_course_counts` using `.update()`, the same way as `lesson_count` / `total_minutes`. It groups progress rows by the course path prefix and counts distinct users. Sort `most_watched`: `["-learners_started", *recommended]`. The number never appears in an API response.

**Rationale:** a single daily query with no read-time join, and catalog sorting stays an indexed column order. Reusing the totals pattern avoids a new table.

**Alternatives:** a count at query time (slow, and would be recomputed on each catalog cache fill); a stats table (a join for no gain).

## R12. Load test

**Decision:** `scripts/progress-load.py` (stdlib + threads, no new dependency) signs in N seeded users on the CI-compose production image and sends 15-second reports for 5 minutes while sampling home, catalog and lesson latency. Recorded in `validation.md` for the dev PC; home-server timing goes to slice 014, as with 004 SC-005.

**Rationale:** the production image runs 3 sync gunicorn workers (**code:** `apps/api/Dockerfile:39`), the real limit to verify. If 13 req/s stresses them, raising the worker count is the first response.

## R13. Save for Visitors

**Decision:** Pressing Save as a Visitor stores `{type, key}` in `sessionStorage` (`moc-pending-save`) and goes to `/auth/login?next=<page>`. On return, the page's `SaveButton` completes the save and clears it. `safeNext` and the social `callback_url` already carry `next` (**code**).

**Rationale:** avoids a `?save=` URL, which anyone could send as a link to make a signed-in user save something. Same-tab `sessionStorage` survives the social redirect. If email verification happens in another tab, the save is lost silently: an acceptable failure for a low-stakes action, and it can simply be pressed again.
