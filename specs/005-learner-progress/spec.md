# Feature Specification: Learner Progress (Slice 005)

**Feature Branch**: `005-learner-progress`

**Created**: 2026-11-05

**Status**: Draft

**Input**: User description: "Slice 005 · Learner progress. Scope: LessonProgress API, resume, auto-complete rules, course progress, local→server merge on sign-in, My Learning, bookmarks, 'Continue learning' rows. Acceptance: resume works across devices, and anonymous progress merges after sign-in. Constraints: see constitution I–IX." (see `docs/08-slice-roadmap.md` § 005, `docs/02-course-structure.md` §§ 4–5, `docs/03-domain-model.md`, `docs/04-roles-permissions.md` (Learner), `docs/05-information-architecture.md` (home row 4); items deferred to this slice by `specs/003-course-catalog/spec.md` FR-018, FR-024 and `specs/004-video-pipeline/spec.md` FR-019)

## Clarifications

### Session 2026-11-05

- Q: Should the catalog's "Most watched" sort be built in this slice? → A: Yes. Rank courses by how many learners have started them, using a total that refreshes periodically.
- Q: Should visitors who aren't signed in see their on-device progress everywhere a signed-in learner does, or only on lesson pages? → A: On learning pages only. Visitors get resume, ticks and course progress on course and lesson pages; the "Continue learning" row, progress rings and path progress are for signed-in Learners only.
- Q: How many people should the site handle watching videos at the same moment, for the first year or so on the home server? → A: Up to 200 at once (about 13 progress saves per second), written directly without a separate buffer and load-tested once.

## User Scenarios & Testing *(mandatory)*

Actors:
- **Visitor:** anyone on the public site who is not signed in. Progress stays on their device.
- **Learner:** any signed-in user. Progress, saved items and My Learning belong to them alone.

### User Story 1 - A learner picks up a lesson where they left off, on any device (Priority: P1)

A Learner watches 12 minutes of a video lesson on their laptop and closes the tab. That evening they
open the same lesson on their phone. The video is ready at 12:00, with a small "Resuming from 12:00"
notice and a way to start over. An article they half read reopens at the same reading depth. The
course landing page's main button now says **Resume lesson X** instead of **Start learning**.

**Why this priority**: it is the slice's first acceptance criterion and the main reason to sign in.

**Independent Test**: as one Learner in two separate browser sessions, watch part of a video in the first, leave, open the lesson in the second, and confirm playback is offered from the saved position (within 15 seconds of where the first session stopped). Repeat with an article and with a YouTube-provider lesson.

**Acceptance Scenarios**:

1. **Given** a Learner playing a video, **When** 15 seconds of playback pass, or they pause, or they leave the page, **Then** their position and percentage are saved without interrupting playback.
2. **Given** a saved position, **When** the Learner opens that lesson on another device, **Then** the player starts from that position, shows a "Resuming from mm:ss" notice and offers "Start over".
3. **Given** a lesson link with a start time (`?t=`), **When** it is opened, **Then** the link's time wins over the saved position.
4. **Given** a lesson the Learner has completed, or whose saved position is within the last 5% of the video, **When** they open it again, **Then** it starts from the beginning and keeps its completed state.
5. **Given** a Learner reading an article, **When** they scroll and later reopen it on another device, **Then** the reader offers to continue from the saved reading depth.
6. **Given** a Learner who has touched lessons in a course, **When** they open the course landing page, **Then** the main button reads **Resume lesson X**, pointing at the lesson they touched last; with no progress it reads **Start learning**.
7. **Given** saving fails (offline, server error), **When** the connection returns, **Then** the newest unsaved position is sent; playback and reading are never interrupted and no error dialog appears.

---

### User Story 2 - Lessons complete themselves and the course shows how far along the learner is (Priority: P1)

A Learner finishes watching a lesson. At 90% it is marked complete without any action on their part.
The curriculum shows a done tick and the progress bar moves. The footer offers **Next**, which starts
automatically after a 5-second countdown they can cancel. Reaching the end of an article completes it
too. A resource lesson, which has nothing to watch, has a **Mark complete** button, also available on
every other lesson.

**Why this priority**: completion rules are the domain core of the slice. Course progress, My Learning and every progress display depend on them.

**Independent Test**: as a Learner, seek a video past 90% of real watching and confirm the lesson is complete, the sidebar ticks it and course progress goes up by one lesson. Scroll an article to its end and confirm the same. Use Mark complete on a resource lesson, then undo it.

**Acceptance Scenarios**:

1. **Given** a video lesson, **When** the Learner's reported percentage reaches 90%, **Then** the server marks it complete and records when.
2. **Given** an article lesson, **When** the Learner scrolls to its end, **Then** it is marked complete.
3. **Given** any lesson, **When** the Learner presses **Mark complete**, **Then** it is complete at once; pressing it again ("Completed: undo") returns it to not complete, and automatic completion can happen again later.
4. **Given** a completed lesson, **When** the Learner rewatches it or scrolls back, **Then** it stays complete, and its completed date doesn't change.
5. **Given** a course, **When** any lesson's state changes, **Then** course progress (completed lessons out of currently public lessons) is correct on the landing page, curriculum sidebar and My Learning, in both languages.
6. **Given** a Learner has completed a Hindi lesson, **When** they switch to the English version of that lesson, **Then** it shows as complete: progress belongs to the lesson, not to one language version.
7. **Given** a video lesson with a next lesson, **When** the video ends, **Then** a 5-second countdown to the next lesson starts, which can be cancelled by mouse, keyboard or touch, and is announced to screen readers. The last lesson of a course shows no countdown and offers a link back to the course instead.
8. **Given** a course whose only lesson is complete, or all of whose lessons are complete, **When** new lessons are later published, **Then** the course returns to "in progress" with the new total; the completed lessons stay complete.

---

### User Story 3 - A visitor's progress follows them when they sign in (Priority: P2)

A Visitor watches two lessons without an account. The site remembers their place on that device, and
shows ticks and resume just as it does for a Learner, plus a gentle "Sign in to keep your progress on
all your devices" note. When they sign up or sign in, their progress moves to their account without
any question being asked, keeping the furthest progress from either side.

**Why this priority**: it is the slice's second acceptance criterion, but needs US1 and US2 to exist first.

**Independent Test**: as a Visitor, watch part of one lesson and complete another. Sign up (and, separately, sign in to an account with its own progress on the same lessons). Confirm the merged result on a second device, and that the device no longer holds the anonymous copy.

**Acceptance Scenarios**:

1. **Given** a Visitor, **When** they play or read lessons, **Then** position, percentage and completion are kept only on their device, nothing about them reaches the server, and resume, ticks and course progress work on that device using the same rules.
2. **Given** anonymous progress on the device, **When** the Visitor signs in or signs up by any method (email, Google, Facebook), **Then** it is merged into their account automatically, and removed from the device once the server confirms.
3. **Given** the same lesson has progress on both sides, **When** merged, **Then** completion wins over not complete (keeping the earliest completion date), the highest percentage is kept, and the position comes from whichever side was updated last.
4. **Given** the merge is interrupted, or the same data is sent twice, **When** it is retried, **Then** the result is the same as one merge: nothing is lost or double counted.
5. **Given** anonymous data refers to a lesson that no longer exists or isn't public, or is malformed or tampered with, **When** merged, **Then** that entry is dropped without failing the others, and completion rules are applied by the server.
6. **Given** a Learner signs out, **When** they continue on that device, **Then** their account's progress is not shown, and new progress is anonymous and stored on the device again.

---

### User Story 4 - My Learning and "Continue learning" bring the learner back (Priority: P2)

A Learner opens My Learning and sees what they are in the middle of, what they have finished, what
they saved and the learning paths they have started. On the home page and the catalog, a "Continue
learning" row shows their most recent courses, with one tap back into the right lesson. Course cards
show a progress ring.

**Why this priority**: it turns stored progress into a reason to come back, but the core tracking works without it.

**Independent Test**: as a Learner with progress in several courses, confirm the sections and order of My Learning, the rows on home and catalog, and that a brand-new Learner sees helpful empty states and no empty row. As a Visitor, even one with progress on the device, confirm the home page and catalog show no row, ring or layout shift.

**Acceptance Scenarios**:

1. **Given** a Learner, **When** they open `/me/learning`, **Then** they see **In progress**, **Completed**, **Saved** and **Paths**, most recently touched first, each entry linking to the right place, with the "Coming soon" placeholder gone.
2. **Given** a Learner with no activity, **When** they open My Learning, **Then** each section shows a short empty state with a link to the catalog.
3. **Given** a Learner with courses in progress, **When** they open the home page or the unfiltered catalog, **Then** a "Continue learning" row shows up to 6 courses, most recent first, each with cover, title, progress and next lesson. Fully completed courses aren't included.
4. **Given** a Learner with no resumable course, or any Visitor, **When** the page loads, **Then** no row and no reserved empty space appears.
5. **Given** a course card shown to a Learner with progress in that course, **When** rendered, **Then** it shows a progress ring with a text alternative; cards otherwise look exactly as they did. The public page stays cacheable and identical for everyone before the personal data loads.
6. **Given** a Learner with progress on a learning path, **When** the Learner opens the path page, **Then** each step shows its course progress and a **Continue path** button leads to the first unfinished course.
7. **Given** a course or lesson with progress that has since been unpublished, **When** My Learning loads, **Then** it is left out without errors, and the data is kept in case it returns.

---

### User Story 5 - A learner saves courses and lessons for later (Priority: P3)

From a course landing page or a lesson, a Learner presses **Save**. The item appears under Saved in
My Learning. Pressing it again removes it. A Visitor who presses Save is taken to sign in and comes
back with the item saved.

**Why this priority**: useful but independent of progress tracking, and the smallest learner value of the set.

**Independent Test**: save a course and a lesson, confirm both under Saved and the pressed state on a second device, remove one, and confirm it is gone. As a Visitor, press Save and confirm the return trip completes the save.

**Acceptance Scenarios**:

1. **Given** a Learner on a course or lesson page, **When** they press **Save**, **Then** the button shows the saved state at once and the item appears in My Learning → Saved; pressing again removes it. If the server refuses, the button returns to its real state with a message.
2. **Given** an item is saved twice (double click, two devices), **Then** it appears once.
3. **Given** a Visitor presses **Save**, **When** they complete sign-in, **Then** they return to the same page and the item is saved.
4. **Given** a saved item is unpublished, **When** My Learning loads, **Then** it isn't listed, and it returns if republished.
5. The Save control is a real toggle button with its pressed state exposed to assistive technology, in English and Hindi.

---

### Edge Cases

- **Two devices at once:** progress from both is accepted. Position follows the latest report by server time; percentage only rises; completion never reverts by itself.
- **Seeking is not watching, but is treated simply:** percentage comes from the current position relative to duration. Seeking to 90% completes a lesson. Learning here is voluntary and free, so nothing is gained by policing it.
- **Replaced video or changed duration:** a saved position past the new end starts from the beginning. Completion stays.
- **Video not playable (processing, failed, removed):** no progress is reported; earlier progress stays.
- **Very short videos and articles:** a video under 30 seconds saves on pause and leave only. An article that fits on one screen completes after it has been on screen for 5 seconds, because it can't be scrolled.
- **Trailers and embeds:** course trailers, CMS video blocks and `/embed/video` don't report progress. Only lesson playback (including the masterclass lesson) does.
- **Masterclass:** the page's single lesson uses the same progress, resume and completion. Marker clicks are ordinary seeks.
- **Unpublished content:** a request to record progress on a lesson the public can't see is refused. Staff previewing drafts record nothing.
- **Course totals:** progress counts only currently public lessons, using the existing public rule. Completed lessons that are later unpublished don't count towards the total, or inflate it above 100%.
- **Local storage unavailable or full (private browsing):** the player and reader work normally; progress just isn't remembered. Oldest entries are dropped first when the local limit is reached.
- **Slow personal data:** public pages render fully without it. Ticks, rings and resume labels appear when they arrive, without moving the layout.
- **Unload reliability:** the final save on leaving a page must survive the page closing, including on mobile browsers switching apps.
- **Language switch mid-lesson:** position and completion carry over; the two language versions of a lesson share one progress record.
- **Sign-in on a shared device:** only anonymous data is merged, and a merge happens once. A Learner's own progress is never written to the device's anonymous store.

## Requirements *(mandatory)*

### Functional Requirements

**Progress recording**

- **FR-001**: The system MUST store, for each Learner and lesson, the position, percentage, last-touched time and completion time. One lesson has one record per Learner, shared by all its language versions.
- **FR-002**: While a video plays, position MUST be reported every 15 seconds and on pause, end and page leave. The last report on leaving MUST be delivered even as the page closes. Reports MUST NOT interrupt playback, and failed reports MUST be retried with the newest value only.
- **FR-003**: For articles, percentage and position MUST come from reading depth (how far through the article the reader has reached), reported at most every 15 seconds and on leave.
- **FR-004**: A record's percentage MUST only rise, with one exception: undoing completion resets it to 0, so that the old value can't immediately complete the lesson again. Position MUST follow the latest report. "Start over" moves the position only. Automatic completion MUST be decided from the value in the current report, not the stored one.
- **FR-005**: Progress endpoints MUST accept only the signed-in user's own data, MUST refuse lessons that aren't public, and MUST validate ranges (percentage 0–100, position ≥ 0). Reporting MUST be rate-limited in a way normal playback never reaches.
- **FR-006**: Saving progress MUST NOT slow playback or page rendering, and MUST handle the expected load on the home server: one report per 15 seconds per active viewer, up to 200 concurrent viewers (about 13 saves per second), with each save durable when acknowledged (see SC-006).

**Completion**

- **FR-007**: Completion rules MUST be decided by the server (constitution I): a video lesson completes at ≥ 90%; an article lesson completes at the end of the article (≥ 95% reading depth, or the one-screen rule in Edge Cases); a resource lesson completes only by **Mark complete**.
- **FR-008**: Every lesson MUST have **Mark complete** with an undo. Undo clears the completion time and allows automatic completion again.
- **FR-009**: Once complete, a lesson MUST stay complete until the Learner undoes it, and its completion time MUST NOT change on rewatching.
- **FR-010**: After a video lesson ends and a next public lesson exists, a 5-second cancellable countdown MUST lead to it. It MUST be operable by keyboard and announced to assistive technology. Next and Previous MUST always be available in the lesson footer. The last lesson MUST link back to the course.

**Resume and course progress**

- **FR-011**: A lesson opened with saved progress MUST resume per the US1 rules: from the saved position with a notice and "Start over"; from the beginning if completed or within the last 5%; a `?t=` link always wins.
- **FR-012**: Course progress MUST be derived, never stored by hand: completed public lessons / public lessons. A "resume lesson" is the last lesson touched in that course; if that lesson is complete, it is the next unfinished public lesson after it, and if none, the first lesson.
- **FR-013**: The course landing page MUST show **Start learning** or **Resume lesson X**, and a done tick for each completed lesson in the curriculum. The lesson page's curriculum MUST show ticks and the course's progress.
- **FR-014**: Public pages MUST stay cacheable and identical for all visitors: personal data (ticks, rings, resume labels, rows) MUST be added after load through the API, without layout shift and without adding to the home page's JavaScript budget.

**Anonymous progress and merge**

- **FR-015**: A Visitor's progress MUST be kept only on their device, using the same data shape and the same completion rules, capped at 500 lessons (oldest dropped first). It MUST be shown on course and lesson pages only (resume, ticks, course progress). Nothing identifying is sent to the server. Rules are mirrored on the device only to display local state; the server re-decides them on merge.
- **FR-016**: On any sign-in or sign-up (email, Google, Facebook, including returning from a social provider), local progress MUST be merged into the account automatically and without a question, and removed from the device after the server confirms.
- **FR-017**: Merge rules MUST be: completion wins (earliest completion time kept); highest percentage kept; position from the most recently touched side; the server re-validates each entry and applies FR-007. Merging MUST be idempotent. Invalid or non-public entries MUST be skipped without failing the rest. Each merge MUST accept at most the 500-entry cap.
- **FR-018**: Visitors with local progress MUST see a dismissible, non-blocking note that signing in keeps their progress across devices.
- **FR-019**: After sign-out, the device MUST show no account progress.

**My Learning and rows**

- **FR-020**: `/me/learning` MUST show **In progress**, **Completed**, **Saved** and **Paths**, ordered by most recent activity, with paging for long lists, and empty states. Items not currently public are left out, but their data is kept.
- **FR-021**: A course is **In progress** if at least one of its public lessons has progress and not all are complete; **Completed** if all public lessons are complete and there is at least one. A path appears under **Paths** if any of its courses has progress.
- **FR-022**: "Continue learning" MUST appear on the home page (position per `docs/05` § Home) and the unfiltered catalog for Learners only, with up to 6 in-progress courses, and MUST NOT render or reserve space when empty. Visitors never get the row: the home page and catalog MUST NOT display local progress. The only use of local data outside course and lesson pages is the merge after sign-in (FR-016), which can happen on any page.
- **FR-023**: Course cards MUST show a progress ring to a Learner with progress in that course, with a text alternative (e.g. "40% complete"). Visitors see no rings.
- **FR-024**: The learning path page MUST show a Learner's progress per course and **Continue path**, leading to the first unfinished course. Visitors see the path page as it is today.
- **FR-024a**: The catalog MUST offer a **Most watched** sort, ranking public courses by the number of distinct Learners who have started them (at least one lesson record), highest first, with ties broken by the Recommended order. The total MUST refresh periodically (at least daily), not on each report. Only the ordering is public: the per-course number isn't displayed, and no individual's activity can be derived from it.

**Bookmarks**

- **FR-025**: Learners MUST be able to save and unsave courses and lessons, and see them in My Learning → Saved. Saving is idempotent. The model targets content generically so later slices can save other content (`docs/03`); only courses and lessons are exposed now.
- **FR-026**: A Visitor pressing **Save** MUST go to sign-in and return with the item saved.

**Privacy, API and quality**

- **FR-027**: A Learner's progress and bookmarks MUST be private to them. They MUST be included in the account's data export and permanently removed with the account purge (slice 001, constitution VI). Progress and bookmarks MUST NOT be visible to other Learners. Staff may see them only as aggregates in this slice (no per-learner view).
- **FR-028**: All capabilities MUST be exposed through documented API endpoints used through the generated client, ready for the mobile app (constitution I).
- **FR-029**: All new text MUST exist in English and Hindi. All controls MUST meet WCAG 2.2 AA in both themes, including keyboard use and reduced motion (the countdown's visual animation; the ring).
- **FR-030**: This slice MUST NOT regress any performance budget: home JS ≤ 150 KB, LCP ≤ 2.0 s, CLS ≤ 0.1.

### Key Entities

- **Lesson progress**: one Learner + one lesson (across language versions): position, percentage, last-touched time, completion time.
- **Course progress** (derived): completed public lessons, total public lessons, percentage, resume lesson, last-touched time.
- **Bookmark**: one Learner + one piece of saved content (course or lesson now, generic by design), saved time.
- **Local progress** (device only): the same fields as lesson progress, kept for a Visitor until merged.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A Learner who stops a video on one device and opens it on another resumes within 15 seconds of where they stopped, for self-hosted and YouTube lessons, in 100% of automated cross-session checks.
- **SC-002**: A Visitor's progress appears on a second device after sign-in with no data loss across sign-up, sign-in with overlapping progress, a repeated merge and an interrupted merge (automated checks for all four).
- **SC-003**: Completion is correct at each threshold: 89% doesn't complete, 90% does, for video; the article and resource rules likewise; verified by automated tests for all three lesson kinds and two language versions.
- **SC-004**: Home JS stays ≤ 150 KB, LCP ≤ 2.0 s and CLS ≤ 0.1 in CI; a signed-in Learner with a "Continue learning" row also stays at CLS ≤ 0.1 (measured once, recorded in validation.md).
- **SC-005**: In a lesson session, at most one progress request is sent per 15 seconds during playback, and playback shows no visible stall caused by saving.
- **SC-006**: The home server class of machine handles 200 concurrent viewers reporting progress with the site's usual page response times intact (measured once, recorded in validation.md; server timing may be deferred to slice 014 as in slice 004).
- **SC-007**: Automated accessibility checks of My Learning, the lesson footer and countdown, and the Save control show 0 serious or critical violations in both themes and languages.
- **SC-008**: Exported data contains progress and bookmarks, and after the purge no progress or bookmark for the account remains (automated tests).

## Assumptions

- Progress belongs to the lesson's language-independent identity (`translation_key`), matching how course structure is already shared.
- Seeking counts: percentage is position / duration, not unique seconds watched. Free, voluntary learning doesn't justify the cost of watched-range tracking.
- Certificates, streaks, quizzes and reminders aren't part of this slice or the roadmap brief.
- Per-learner reports for staff are out of scope.

## Dependencies & Out of Scope

- Depends on slices 001 (accounts, export, purge), 003 (course structure, public rule) and 004 (player, `moc:video-time` events).
- Likes, comments and the Comments tab: slice 006. Share bar and "share at current time": slice 008. Search and recommendations: slice 010. Mobile app: later. The course landing's secondary actions: Save is in this slice, Share stays in 008.
