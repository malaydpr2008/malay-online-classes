# Feature Specification: YouTube Playlist Sync (Slice 007a)

**Feature Branch**: `007a-youtube-playlist-sync`

**Created**: 2026-11-08

**Status**: Draft

**Input**: User description: "Slice 007a · YouTube playlist sync. Goal: a course can be managed from a YouTube playlist, and the website follows. Scope: link a playlist to a course or chapter; a scheduled read-only sync; YouTube owns each video's title, description, thumbnail and playlist order; the website owns chapters, Hindi text and publishing. New videos arrive as drafts. A video removed from YouTube shows as unavailable and alerts the editor. Acceptance: a title edited on YouTube updates on the site after the next sync, a new playlist video appears as a draft, and a daily sync stays well inside the free quota."

## Clarifications

### Session 2026-11-08

- Q: What happens to a lesson whose video is taken out of the playlist but is still on YouTube? → A: It is hidden like an unavailable video and the Editor is alerted; the Editor can delete it or choose "Keep on the website", which detaches it from sync and makes it public again if it was published.
- Q: Does the sync use Hindi titles and descriptions the channel added on YouTube? → A: Only to prefill: if a synced lesson has no Hindi version on the site yet, the sync creates the Hindi draft from YouTube's Hindi text. Once a Hindi version exists, YouTube's Hindi is never used again.
- Q: Where does a video's YouTube description appear? → A: On the public lesson page, as an "About this video" section (plain text, safe links) above the Editor's own notes.
- Q: How is the YouTube key handled during the slice? → A: Build and test against recorded YouTube responses; the owner adds the key to the dev settings later, and the live checks (unlisted playlist, Hindi translations) are recorded in `research.md` before merge.

## User Scenarios & Testing *(mandatory)*

Actors:
- **Editor:** a Content Editor. Links playlists, runs a sync, arranges synced lessons into chapters, writes Hindi text; can't publish when the review workflow is on.
- **Publisher:** a Reviewer, Admin or Super Admin. Publishes synced lessons.
- **Visitor / Learner:** sees the published course; never sees YouTube's raw state directly.
- **The sync:** the scheduled job that reads YouTube. It never writes to YouTube and never publishes anything new.

"Linked playlist" means a YouTube playlist joined to one course or one chapter. "Synced lesson" means a video lesson the sync created or adopted for a playlist item.

Ownership rule (applies everywhere):

| Owned by YouTube (sync overwrites) | Owned by the website (sync never touches) |
|---|---|
| English lesson title, video title | Chapters (which chapter a lesson is in, chapter titles and order) |
| Video description (shown as the lesson's "About this video" text) | Hindi text of every field |
| Thumbnail (the video's poster) | Publishing, unpublishing, review workflow |
| Order of lessons inside a chapter (playlist order) | Slug and lesson address |
| Duration | Markers, captions, transcript, notes body, resources, comments setting |

### User Story 1 - An editor links a playlist and gets draft lessons (Priority: P1)

An Editor opens a series course in the admin and links a YouTube playlist to the course, or to one of its chapters, by pasting the playlist link. The first sync runs at once. Each video in the playlist becomes a draft video lesson in the linked chapter (for a course link, in the course's chosen landing chapter), in playlist order, with YouTube's title, description, thumbnail and duration. Nothing goes live: a Publisher reviews and publishes the lessons like any other.

**Why this priority**: it delivers the second acceptance criterion ("a new playlist video appears as a draft") and every other story needs a linked playlist.

**Independent Test**: with a recorded YouTube response for a 3-video playlist, link it to a chapter; confirm three draft lessons with the right titles, durations, posters and order exist, none is public, and the course's public lesson count is unchanged.

**Acceptance Scenarios**:

1. **Given** a series course with one chapter, **When** an Editor pastes a playlist link (youtube.com/playlist?list=…, or a watch link with `list=`) and links it to the chapter, **Then** the link is saved and a sync starts; the admin shows its progress and result ("3 new lessons, 0 updated").
2. **Given** a link to the whole course, **When** the sync finds new videos, **Then** they are created as drafts in the course's landing chapter (chosen when linking; the first chapter by default).
3. **Given** a playlist that already has lessons on the site, **When** a new video is added to it on YouTube, **Then** after the next sync it appears as a draft lesson in playlist position, and existing lessons are unchanged except for YouTube-owned fields.
4. **Given** a playlist video that the course already uses as a YouTube-provider lesson (added by hand in slice 004), **When** the playlist is linked, **Then** that lesson is adopted as a synced lesson instead of being duplicated.
5. **Given** an invalid link, a playlist that doesn't exist, or a playlist the site can't read (private), **When** the Editor saves, **Then** they get a clear message ("This playlist can't be read. Make it public or unlisted.") and nothing is linked.
6. **Given** a playlist already linked to another course or chapter, **When** an Editor tries to link it again, **Then** they are told where it is linked and nothing changes.

---

### User Story 2 - A change on YouTube reaches the website (Priority: P1)

The teacher edits a video's title, description or thumbnail on YouTube, or reorders the playlist. After the next sync (daily, or when an Editor presses "Sync now"), the website shows the new title, description, poster and order on the course page, lesson page, catalog cards and search, in English. Published lessons stay published; the editor's unpublished draft changes are not published by the sync.

**Why this priority**: it is the first acceptance criterion ("a title edited on YouTube updates on the site after the next sync") and the reason for the slice.

**Independent Test**: with a published synced lesson, change the recorded YouTube title and description, run the sync, and confirm the live English lesson page and course curriculum show the new text within the site's usual refresh time, while the Hindi page keeps its Hindi title.

**Acceptance Scenarios**:

1. **Given** a published synced lesson, **When** its YouTube title changes and the sync runs, **Then** the English lesson title and the video's title change on the live site within 10 s of the sync finishing, and the change is in the page history as made by "YouTube sync".
2. **Given** a published synced lesson with unpublished draft edits by an Editor, **When** the sync changes its title, **Then** the live page and the draft both get the new title, and the draft's other edits stay unpublished.
3. **Given** a reordered playlist, **When** the sync runs, **Then** synced lessons inside each chapter follow the new playlist order; lessons in other chapters and non-synced lessons keep their places relative to them as described in FR-010.
4. **Given** a lesson an Editor moved to another chapter of the same course, **When** the sync runs, **Then** it stays in that chapter (the website owns chapters).
5. **Given** a changed thumbnail on YouTube, **When** the sync runs, **Then** the video's poster is replaced with the new thumbnail.
6. **Given** nothing changed on YouTube, **When** the sync runs, **Then** no page revision is created and no cache is refreshed.
7. **Given** a synced lesson, **When** an Editor opens it in the admin, **Then** the YouTube-owned fields are shown read-only with "Managed by YouTube; edit it on YouTube".

---

### User Story 3 - A video that disappears from YouTube is handled safely (Priority: P1)

A video in a linked playlist is deleted, made private, or taken down. At the next sync the lesson shows as unavailable: Visitors no longer see it (the slice 004 rule that a video lesson is public only while its video plays), the course totals update, and the Editor is alerted in the admin and by email. If the video comes back, the lesson returns by itself.

**Why this priority**: it is in the slice scope, and without it the site would show broken players.

**Independent Test**: with a published synced lesson, make the recorded response report the video as private, run the sync, and confirm the lesson is gone from the public course, totals drop by one lesson, the admin lists the problem, and one email is sent. Restore the response and confirm the lesson returns with no new email.

**Acceptance Scenarios**:

1. **Given** a published synced lesson, **When** its video is deleted or private on YouTube, **Then** after the sync the video is marked Unavailable, the lesson is no longer public, and course totals are recomputed.
2. **Given** a video that became unavailable, **Then** the Editors responsible for the link get one email (in their language) naming the course and lesson, and the admin's "YouTube sync" page and the lesson's admin page show the problem. The same problem is not emailed again on later syncs.
3. **Given** an unavailable video that becomes public or unlisted again, **When** the sync runs, **Then** it is playable again, the lesson is public again if it was published, and no email is sent.
4. **Given** a video removed from the playlist but still on YouTube, **When** the sync runs, **Then** the lesson is hidden from the public course like an unavailable video, and the Editor is alerted once ("left the playlist").
5. **Given** a lesson hidden because its video left the playlist, **When** the Editor chooses "Keep on the website", **Then** the lesson is detached from sync, becomes public again if it was published, and later syncs leave it alone. If the video is put back in the playlist before that, the lesson returns by itself.

---

### User Story 4 - The sync stays inside the free quota and is visible (Priority: P2)

The sync runs once a day by itself. An Admin can see, per linked playlist, when it last synced, what changed, any problem, and how much of the daily YouTube allowance the site used. If the allowance runs low or the key is missing or rejected, the sync stops cleanly and tells the Admin, and the website keeps working with the last known data.

**Why this priority**: it carries the third acceptance criterion ("a daily sync stays well inside the free quota") and keeps the feature safe to leave unattended.

**Independent Test**: run a sync of 10 playlists of 200 videos with recorded responses, read the units counted, and confirm the total is far below the daily allowance; then simulate an exhausted allowance and a rejected key and confirm a clear admin message, no lesson changes, and no crash.

**Acceptance Scenarios**:

1. **Given** linked playlists, **Then** the sync runs once a day at a quiet hour (India time) without anyone pressing anything.
2. **Given** a daily sync of 10 playlists with 200 videos each, **Then** it uses at most 100 units of the 10,000-unit daily allowance (two reads per 50 videos per playlist), and the units used are recorded per run.
3. **Given** an Editor presses "Sync now" repeatedly, **Then** a playlist syncs at most once a minute, and the site stops all syncing for the day once its own daily ceiling (well below YouTube's limit) is reached, telling the Admin.
4. **Given** the YouTube key is missing, invalid, or YouTube is down, **Then** the sync records the error, changes nothing on the site, and tries again on the next run. A rejected key alerts the Admin at once; YouTube being down alerts the Admin once after 3 failed runs in a row.

---

### User Story 5 - Hindi stays the website's own (Priority: P2)

The Hindi version of a synced lesson is written on the website, through the usual translation screens. A YouTube title change never overwrites a Hindi title; the Hindi page is flagged as needing a translation update, as with any English change. When the channel has added Hindi titles and descriptions on YouTube and the lesson has no Hindi version on the site yet, the sync uses them once to create the Hindi draft; after that, the website's Hindi is never touched.

**Why this priority**: the ownership rule depends on it, but the English flow works without it.

**Independent Test**: with a synced lesson that has a Hindi version, change the English title on YouTube and sync; confirm the Hindi page keeps its title and the translation screen shows the English source changed.

**Acceptance Scenarios**:

1. **Given** a synced lesson with a Hindi translation, **When** the YouTube title changes, **Then** the Hindi title is unchanged and the translation is marked out of date.
2. **Given** a synced lesson without a Hindi translation and no Hindi text on YouTube, **Then** the Hindi site falls back to English with the usual notice (slice 002 behaviour).
3. **Given** a new or untranslated synced lesson whose YouTube video has a Hindi title and description, **When** the sync runs, **Then** a Hindi draft version is created with that title and "About this video" text (not published), and the next YouTube Hindi change is ignored once that Hindi version exists.
4. **Given** the key can't read YouTube's translations, **Then** the sync works as with "no Hindi text on YouTube" and records that once in the run log.

---

### User Story 6 - An editor unlinks a playlist (Priority: P3)

An Editor unlinks a playlist. Its lessons stay on the site as ordinary YouTube-provider lessons that the website now owns completely; nothing is deleted or unpublished.

**Why this priority**: needed to recover from a mistaken link or a move off YouTube, but rare.

**Independent Test**: unlink a playlist with published lessons; confirm the lessons remain public, their fields become editable, and later syncs don't touch them.

**Acceptance Scenarios**:

1. **Given** a linked playlist, **When** an Editor unlinks it and confirms, **Then** its lessons stay as they are, become fully editable, and are no longer changed by the sync.

### Edge Cases

- A live stream or premiere that hasn't happened yet: skipped until it has a duration; then it arrives as a draft.
- A YouTube Short in a playlist: treated like any other video.
- The same video in two linked playlists: one video in the library, one lesson per linked chapter or course where it appears.
- A video an Editor deleted on the website but still in the playlist: not recreated by later syncs; the admin shows it as "skipped on the website" with a "Bring back" action.
- A video title longer than the site's title limit: shortened with an ellipsis, and the full title kept on the video.
- A course link whose landing chapter is deleted: new videos go to the course's first chapter; if it has none, the sync creates a chapter named "New videos" as a draft.
- A course that is not a series (masterclass or text): linking is refused.
- A playlist with more than 500 videos: synced fully, in pages, still inside the ceiling.
- A sync that fails half-way: no partial order change is saved for that playlist; the next run starts again.
- Two syncs of one playlist at the same time ("Sync now" during the daily run): the second waits or is skipped; never both.
- A video's YouTube description containing links: links are shown as plain safe links; any other markup is shown as text.

## Requirements *(mandatory)*

### Functional Requirements

**Linking**
- **FR-001**: An Editor or Admin MUST be able to link a YouTube playlist (by link or playlist id) to one series course or to one chapter of a series course, and unlink it. A playlist MAY be linked only once in the whole site; a course MAY have one course link or several chapter links, not both.
- **FR-002**: A course link MUST name a landing chapter for new videos (the first chapter by default).
- **FR-003**: Linking MUST check that the playlist can be read before saving, and refuse with a plain message when it can't.

**Syncing**
- **FR-004**: The sync MUST only read from YouTube. It MUST run every linked playlist once a day and when an Editor presses "Sync now" for one playlist.
- **FR-005**: Each new playable playlist video MUST become a draft video lesson (never published by the sync), backed by one YouTube-provider video in the video library (reused if the library already has that YouTube video), with title, description, thumbnail and duration from YouTube.
- **FR-006**: The sync MUST overwrite only the YouTube-owned fields listed in the ownership table, on both the live and the latest draft version of a lesson, without publishing anything else in the draft. Every change MUST be recorded in the page history and audit log as "YouTube sync".
- **FR-007**: Changes to live lessons MUST reach the public site within 10 s of the sync finishing (the site's existing cache refresh), and an unchanged playlist MUST cause no page change and no cache refresh.
- **FR-008**: A lesson's slug and address MUST NOT change when its YouTube title changes.
- **FR-009**: A synced video's poster MUST be YouTube's own thumbnail and MUST NOT be replaceable by the Editor while it is synced (ADR-0012).
- **FR-010**: Within each chapter, synced lessons MUST follow the playlist's relative order; non-synced lessons in that chapter keep their position relative to the synced lesson before them. Chapters and their order are never changed by the sync.
- **FR-011**: A video that is deleted, private, or otherwise unplayable on YouTube MUST be marked Unavailable; its lessons then stop being public under the existing playable rule, and course totals are recomputed. It MUST become available again by itself when YouTube shows it again.
- **FR-012**: A lesson whose video left the playlist MUST stop being public and alert the Editor, as for an unavailable video. "Keep on the website" MUST detach it from sync (public again if published); the video returning to the playlist first MUST restore it by itself.
- **FR-013**: Lessons deleted by an Editor MUST NOT be recreated by the sync, until an Editor chooses "Bring back".

**Alerts and visibility**
- **FR-014**: A new problem (unavailable video, unreadable playlist, rejected key, ceiling reached) MUST alert by email the Editor who linked the playlist (and Admins, for key and ceiling problems), once per problem, in the recipient's language. Fixed problems clear themselves.
- **FR-015**: The admin MUST have a "YouTube sync" page listing linked playlists with course or chapter, last sync time, result summary, open problems, and the units used today, plus a "Sync now" button per playlist.
- **FR-016**: The lesson's admin page MUST show that it is synced, from which playlist, its YouTube-owned fields read-only, and any open problem.

**Limits and safety**
- **FR-017**: The sync MUST count the YouTube units it uses per run and per day, stop for the day at a site ceiling of 2,000 units, and allow "Sync now" for one playlist at most once a minute.
- **FR-018**: The YouTube key MUST come from the server's secret settings, never from the database, the admin or the repository. Without a key, linking and syncing are disabled with an explanation, and the rest of the site works.
- **FR-019**: A failed or interrupted sync MUST leave each playlist either fully synced or unchanged.
- **FR-020**: YouTube descriptions MUST be shown as plain text with safe links, never as markup.

**Hindi**
- **FR-021**: The sync MUST NOT change any Hindi text. An English change from the sync MUST mark an existing Hindi translation as out of date, as a manual English edit does. YouTube's Hindi title and description MAY be used only to create a lesson's first Hindi version, as a draft, and never once a Hindi version exists.
- **FR-021a**: The public lesson page MUST show the YouTube description as an "About this video" section above the Editor's notes (Hindi page: the Hindi text when it exists, otherwise English with the usual notice), as server-rendered markup with no new client code.

**Language and access**
- **FR-022**: Every new public string ("About this video") and every alert email MUST exist in English and Hindi. Admin screens follow the rest of the CMS admin (English).
- **FR-023**: Content Editors, Reviewers and Admins MAY link, unlink and sync; only Admins see the key and quota status beyond the units count. Visitors and Learners see no part of this.

### Key Entities

- **Playlist link**: a YouTube playlist id joined to one course (with a landing chapter) or one chapter; who linked it and when; last sync time, result and error; playlist title from YouTube.
- **Synced item**: one playlist entry joined to its lesson and video: YouTube video id, playlist position, last-seen YouTube state (title, description, thumbnail, duration, availability), whether it left the playlist, whether an Editor deleted its lesson.
- **Sync run**: one sync of one playlist: start and end, trigger (daily or "Sync now" by whom), counts (new, updated, unavailable, removed), units used, outcome and error.
- **Sync problem**: an open problem on a link or item (kind, first seen, alerted at, cleared at), so each one is emailed once.
- **Video (existing)**: gains the Unavailable state and a "synced" marker; YouTube-owned fields are read-only while synced.
- **Lesson (existing)**: gains the YouTube description shown as "About this video".

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A title edited on YouTube shows on the live English lesson page and course curriculum after the next sync, within 10 s of the sync finishing, in 100% of test runs.
- **SC-002**: A video added to a linked playlist appears as a draft lesson after the next sync and is never public until a Publisher publishes it, in 100% of test runs.
- **SC-003**: A daily sync of 10 playlists × 200 videos uses ≤ 100 units, ≤ 1% of the 10,000-unit free daily allowance; the measured number is recorded in `validation.md`.
- **SC-004**: A video made private or deleted on YouTube is gone from the public course within one sync, and the Editor gets exactly one alert.
- **SC-005**: A sync of 200 unchanged videos creates zero page revisions and zero cache refreshes, and finishes in under 30 s.
- **SC-006**: Linking a playlist and seeing its draft lessons takes an Editor under 2 minutes.
- **SC-007**: Public page performance is unchanged: home JS, LCP and CLS budgets pass as before (this slice adds no client code to public pages).

## Assumptions

- The sync uses one server-side YouTube key with no sign-in to YouTube. Public and unlisted playlists are supported; private playlists are not. The slice is built and tested against recorded YouTube responses; whether a real key reads unlisted playlists and Hindi translations is checked once the owner adds the key, and recorded in `research.md` before merge. If it can't read unlisted playlists, they are refused with a plain message.
- Free quota: 10,000 units a day; reading a page of up to 50 playlist entries and reading details of up to 50 videos cost 1 unit each.
- "Unavailable" on the public site means the lesson is hidden (the slice 004 playable rule), not shown greyed out; the admin shows it as Unavailable.
- The sync runs daily at 03:30 India time.
- The editors responsible for a link are the Editor who linked it; if that account is gone or no longer staff, Admins.
- Captions, markers and transcripts stay website-owned; YouTube's captions are not imported (ADR-0012).
- Only series courses can be linked. Masterclasses and text courses are out of scope.
- Writing to YouTube, channel-wide sync, and OAuth sign-in are out of scope.
