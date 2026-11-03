# Feature Specification: Video Pipeline & Player (Slice 004)

**Feature Branch**: `004-video-pipeline`

**Created**: 2026-11-03

**Status**: Draft

**Input**: User description: "Slice 004 · Video pipeline & player — video lessons and masterclasses play smoothly. Scope: VideoAsset with providers (self, youtube), tus upload UI in admin, Celery ffmpeg HLS ladder, poster and sprite, status updates, Caddy HLS serving, player (hls.js) with speed, quality, captions, markers, PiP, keyboard support, masterclass page, marker paste-parser, transcript tab, block 14. Acceptance: a 2 GB upload survives a network interruption, the HLS output plays on Android Chrome and iOS Safari, and a YouTube provider lesson plays in the same UI. Constraints: see constitution I–IX." (see `docs/08-slice-roadmap.md` § 004, `docs/02-course-structure.md` §§ 2–4, 8, `docs/03-domain-model.md`, `docs/04-roles-permissions.md` (media library), `docs/06-cms-blocks.md` (#14), `docs/09-ops.md`, ADR-0002)

## User Scenarios & Testing *(mandatory)*

Actors:
- **Visitor:** anyone reading the public site, signed in or not.
- **Content Editor:** staff with the Content Editor role. Uploads videos, adds YouTube videos, builds video lessons; submits for review.
- **Reviewer:** staff with the Reviewer role. Sees the media library, approves and publishes lessons.
- **Admin:** Super Admin or Admin. Everything, including deleting videos.

All staff reach the content admin only under the slice-001/002 staff policy (signed in, TOTP set up, 2FA used this session).

### User Story 1 - An editor uploads a large video that survives a network drop (Priority: P1)

A Content Editor opens the media library in the content admin, chooses "Upload video" and picks a
2 GB lecture recording. The upload shows a progress bar, speed and time remaining. Halfway through,
the Wi-Fi drops for a minute; the upload pauses with a clear "connection lost, retrying" message
and continues from where it stopped when the connection returns, without starting over. When the
upload finishes, the video appears in the library as **Processing**, with a progress percentage,
and becomes **Ready** with a poster image, a duration and the list of available qualities. If
processing fails, the video shows **Failed** with a plain reason and a **Retry** button.

**Why this priority**: it is the slice's first acceptance criterion and the only way self-hosted videos enter the platform; everything else plays what this produces.

**Independent Test**: as a Content Editor with 2FA, upload a large file, cut the network mid-upload (browser offline mode or proxy), restore it, and confirm the upload completes having sent each byte range once (no restart), then the asset reaches Ready with poster, duration, renditions and scrub thumbnails.

**Acceptance Scenarios**:

1. **Given** a Content Editor in the media library, **When** they pick a video file, **Then** the upload starts immediately, shows progress (percentage, speed, time remaining) and can be paused, resumed and cancelled.
2. **Given** an upload in progress, **When** the network drops and returns within 24 hours, **Then** the upload resumes from the last confirmed chunk automatically (or, after a page reload, when the editor picks the same file again) and never restarts from zero.
3. **Given** a file that is not a supported video, is larger than the size limit, or has no video stream, **When** it is uploaded, **Then** it is refused with a clear message before or right after upload, and nothing is processed.
4. **Given** a finished upload, **When** processing runs, **Then** the library shows Uploaded → Processing (with progress) → Ready, without the editor refreshing the page, and the site stays responsive for Visitors meanwhile.
5. **Given** a Ready video, **Then** it has a duration, an automatic poster (replaceable by an uploaded image), scrub thumbnails and a set of qualities no higher than the source (e.g. a 720p source gets no 1080p).
6. **Given** processing fails (corrupt file, unsupported codec), **Then** the asset shows Failed with a readable reason, the original is kept, and **Retry** re-runs processing.
7. **Given** any Visitor, **When** they try to fetch the original upload, **Then** it is never reachable from the public site; only the processed streams are.

---

### User Story 2 - A Visitor watches a video lesson in a polished player (Priority: P1)

An editor creates a video lesson inside a series course, picks a Ready video from the library,
pastes chapter markers (`00:00 Intro`, `04:12 Worked example`…), uploads English and Hindi caption
files and a transcript, and publishes. A Visitor opens `/courses/{course}/{lesson}` on a phone:
the poster shows instantly, play starts within a couple of seconds, quality adapts to the
connection, and they can change speed (0.5–2×), pick a quality, turn captions on in either
language, jump using the marker ticks on the timeline or the marker list, see thumbnails while
scrubbing, go fullscreen or picture-in-picture, and control everything from the keyboard on
desktop. The Transcript tab shows the transcript; tapping a line jumps the video to it.

**Why this priority**: it is the second acceptance criterion (plays on Android Chrome and iOS Safari) and the core learner experience the whole platform exists for.

**Independent Test**: seed a Ready self-hosted video lesson with markers, captions (en, hi) and a transcript; open the lesson on Android Chrome and iOS Safari (real devices, recorded in validation.md) and in automated Chromium and WebKit runs; verify playback, quality switch, speed, captions, marker seek, transcript seek, keyboard shortcuts and PiP where the browser supports it.

**Acceptance Scenarios**:

1. **Given** the content admin, **When** an editor creates a lesson, **Then** the kind "video" is now offered; a video lesson requires a video from the library, and its duration comes from the video automatically.
2. **Given** a video lesson, **When** the editor pastes marker lines (`MM:SS label` or `H:MM:SS label`, one per line), **Then** they are parsed into a sorted list of (time, label); invalid lines, duplicate times and times beyond the video's length are reported line by line and nothing is saved until fixed. Marker labels are translatable; times are shared across languages.
3. **Given** a video lesson, **When** the editor uploads caption files (WebVTT, one per language) and a transcript (WebVTT or plain text, per language), **Then** malformed files are refused with the reason, and the published lesson offers exactly the uploaded languages.
4. **Given** a lesson whose video is not Ready, **When** someone tries to publish it, **Then** publishing is refused with the reason ("video still processing" / "video failed").
5. **Given** a published video lesson on a phone, **When** the Visitor presses play, **Then** playback starts and adapts quality to the connection; on iOS Safari and Android Chrome the same controls, captions and markers work.
6. **Given** the player, **Then** it offers play/pause, seek with scrub thumbnails, ±10 s skip, volume/mute, speed (0.5, 0.75, 1, 1.25, 1.5, 1.75, 2×), quality (Auto + each available quality), captions (off / each language), marker ticks on the timeline with labels, fullscreen and picture-in-picture where the browser supports it; the chosen speed, caption language and volume are remembered on the device.
7. **Given** a desktop Visitor with the player focused, **Then** keyboard shortcuts work: Space/K play-pause, J/L −/+10 s, ←/→ −/+5 s, ↑/↓ volume, M mute, C captions, F fullscreen, `<`/`>` speed, 0–9 jump to 0–90 %; every control is reachable by Tab with a visible focus ring and an accessible name, and state changes are announced to screen readers.
8. **Given** a lesson link with a start time (`?t=95` or `?t=1m35s`), **When** it is opened, **Then** the video is positioned at that time (play still needs a press where the browser requires it).
9. **Given** the lesson page on mobile, **Then** the player sticks to the top while scrolling and the tabs below it are *Notes · Transcript · Resources · Curriculum*; tabs with no content are hidden. On desktop the transcript is a panel beside or below the player.
10. **Given** the Transcript tab, **When** the Visitor taps a timed line, **Then** the video seeks to it, and the line being spoken is highlighted while playing (VTT transcripts); plain-text transcripts are shown as text.

---

### User Story 3 - A YouTube-provider lesson plays in the same player (Priority: P1)

An editor adds a video to the library by pasting a YouTube link instead of uploading. It is Ready
at once (no processing); the editor enters its duration if it cannot be read automatically. They
use it in a lesson with markers and captions exactly like an uploaded video. A Visitor sees the
same player controls, marker ticks, marker list, transcript tab and keyboard shortcuts; only
features YouTube does not allow (manual quality pick, picture-in-picture) are hidden. Later an
Admin uploads the original file to the same library entry and switches its provider to
self-hosted; every lesson using it plays the self-hosted stream without being edited.

**Why this priority**: it is the third acceptance criterion and the escape hatch of ADR-0002 (home upload bandwidth is limited; hot videos go to YouTube).

**Independent Test**: create a YouTube-provider asset, use it in a published lesson with 3 markers and an English caption file; verify in automated Chromium that the custom controls play, pause, seek to a marker and change speed through the YouTube player, and that the lesson page shows the same UI as a self-hosted lesson. Switch the asset to self-hosted and verify the lesson now plays HLS.

**Acceptance Scenarios**:

1. **Given** the media library, **When** an editor adds a YouTube link (watch, youtu.be, embed, shorts or live forms), **Then** the asset is created with provider YouTube, status Ready and YouTube's thumbnail as its poster (replaceable); invalid links are refused.
2. **Given** a YouTube-provider lesson, **When** a Visitor opens it, **Then** nothing is loaded from YouTube until they press play (privacy-friendly facade), and after that the same controls drive the YouTube player: play/pause, seek, ±10 s, volume, speed, our captions, marker ticks and keyboard shortcuts.
3. **Given** a YouTube-provider lesson, **Then** the quality menu, scrub thumbnails and picture-in-picture are hidden rather than broken.
4. **Given** an asset with both a processed self-hosted stream and a YouTube link, **When** an Admin switches its provider, **Then** every lesson, masterclass and video block that uses it plays the new provider within 10 s, with markers, captions and transcript unchanged.
5. **Given** a YouTube video that becomes private or is deleted, **When** a Visitor presses play, **Then** the player shows a friendly "video unavailable" message instead of YouTube's error frame.

---

### User Story 4 - A Visitor watches a masterclass on its own cinematic page (Priority: P2)

An Admin publishes a masterclass-format course whose single video lesson has markers, notes,
transcript and resources. Visitors opening `/courses/{slug}` are sent to `/masterclass/{slug}`:
a cinematic page with the player at the top, a clickable chapters rail built from the markers
(the current chapter highlighted while playing), the notes article, transcript, resources and
instructor, all on one page in English or Hindi.

**Why this priority**: masterclasses were authorable but kept non-public in slice 003 until video arrived; this unlocks them, but series video lessons (US2) cover more courses.

**Independent Test**: seed a masterclass course with one video lesson (markers, notes, transcript); open `/courses/{slug}` and `/hi/courses/{slug}` and confirm a permanent redirect to the masterclass page, the chapters rail seeks and highlights, and the lesson URL of that lesson also redirects there.

**Acceptance Scenarios**:

1. **Given** a masterclass course, **Then** it accepts exactly one lesson, of kind video; the admin explains the rule, and the course becomes public once that lesson is published (the slice-003 rule "masterclasses stay non-public" is lifted).
2. **Given** a published masterclass, **When** a Visitor opens `/courses/{slug}` or `/courses/{slug}/{lesson}`, **Then** they are redirected permanently to `/masterclass/{slug}` (same language prefix).
3. **Given** the masterclass page, **Then** it shows the hero player, the chapters rail (time + label; clicking seeks and starts playback), the notes (lesson body), transcript, resources, instructors and course facts; the rail highlights the current chapter during playback.
4. **Given** the catalog, a subject page or a carousel, **Then** masterclass cards link straight to `/masterclass/{slug}`.

---

### User Story 5 - An editor embeds any library video or YouTube video in a page or lesson (Priority: P2)

An editor adds a **Video embed** block (#14) to a CMS page or a lesson body and either picks a
video from the media library (self-hosted or YouTube provider) or pastes a YouTube link, with an
optional caption. Visitors see a poster with a play button; the player loads only when they press
it. The same block also lets a course have a **trailer** shown on its landing page.

**Why this priority**: extends the existing YouTube-only block (slice 002) to uploaded videos and adds course trailers deferred from slice 003; useful but not part of the acceptance criterion.

**Independent Test**: add a Video embed block that uses a self-hosted library video to a standard page and to a lesson body, and a trailer to a course; confirm each shows a poster, plays HLS on click, and that the home page's first-load JS is unchanged.

**Acceptance Scenarios**:

1. **Given** the Video embed block, **When** an editor edits it, **Then** they choose "From the media library" (any Ready asset) or "YouTube link" (existing behaviour, unchanged for existing content), plus title and optional caption.
2. **Given** a page with a video block, **Then** it shows the poster and a play button with no player code loaded until the Visitor presses play; then the full player (US2/US3 controls, without markers unless the asset's lesson defines them) plays inline.
3. **Given** a course with a trailer, **Then** the landing page hero offers "Watch trailer", which plays it in the same player.
4. **Given** the block gallery `/dev/blocks`, **Then** the video block appears in its library and YouTube variants in every theme.

---

### Edge Cases

- Two editors upload the same file: both uploads succeed; the library warns that a video with the same checksum exists and links to it.
- A browser tab is closed mid-upload: the partial upload is kept for 24 hours; picking the same file again resumes it; abandoned partial uploads are deleted after 24 hours.
- The server restarts while a video is processing: the job is retried automatically (at most 3 attempts in total), then marked Failed.
- A very long video (3+ hours) or a vertical/odd-sized video: processed with its aspect ratio kept; the player letterboxes; qualities follow the shorter side.
- A source with no audio track: processed and played normally (volume controls disabled).
- A video that is in use (lessons, masterclass, video blocks, trailers) cannot be deleted; the admin lists where it is used. Unused videos can be deleted by Admins, which removes the original and all streams.
- Markers pasted with Windows line endings, tabs, `00:00 - Intro`, `0:00:00 Intro` or `[00:00] Intro`: all parsed; a label is required; the first marker need not be at 0:00.
- A caption file in the wrong encoding or with overlapping cues: refused with the line number (encoding) or accepted as is (overlaps are valid WebVTT).
- A Hindi page whose lesson has only English captions: English captions are offered, labelled "English".
- The Visitor's browser blocks autoplay or is in data-saver mode: nothing autoplays; play needs a press.
- A slow 3G connection: the lowest quality starts first; the player shows buffering state and never blocks the rest of the page.
- iOS Safari (native HLS): quality is chosen automatically by Safari; the quality menu shows only "Auto" there.
- A lesson's video is replaced by another asset after publishing: the new duration updates the lesson and course totals on publish (slice-003 recomputation).
- A video asset still processing is picked in a draft lesson: allowed in drafts and preview shows "processing"; publishing waits (US2-4).

## Requirements *(mandatory)*

### Functional Requirements

**Media library (video assets)**
- **FR-001**: The content admin MUST provide a **video library**: list (title, provider, status, duration, size, poster, where used), search by title, filter by status and provider, and a detail view.
- **FR-002**: A **video asset** MUST have: title (internal), provider (self / YouTube; Bunny is reserved for later and not offered), YouTube video id (for YouTube), status (uploaded / processing / ready / failed) with progress and failure reason, duration, width/height, poster (automatic or uploaded, alt text), scrub thumbnails (self only), list of available qualities, original file (private), size and checksum, created by and dates. One asset can be used by many lessons, blocks and trailers.
- **FR-003**: Permissions MUST follow `docs/04-roles-permissions.md` "Media library": Admins create, view, edit and delete; Content Editors create, view and edit; Reviewers view; everyone else (including Instructor-role users in this slice) has no access. Every create, edit, provider switch, retry and delete MUST be recorded in the admin audit history.

**Upload**
- **FR-004**: Uploads MUST be resumable and chunked (chunks ≤ 50 MB, constitution "Media"), resume automatically after network loss and after a page reload when the same file is chosen again within 24 hours, and show progress, speed and time remaining with pause, resume and cancel.
- **FR-005**: Accepted inputs MUST be MP4, MOV, MKV and WebM files up to **5 GB**; the file type is checked before upload (extension and type) and again on the server (it must contain a decodable video stream). Refused files never reach processing.
- **FR-006**: Only signed-in staff with upload permission (FR-003) and the staff 2FA session MAY upload; unfinished uploads older than 24 hours MUST be deleted automatically.

**Processing**
- **FR-007**: A finished upload MUST be processed in the background into an adaptive stream with qualities from 360p up to the source's height, capped at 1080p (rungs 360p, 480p, 720p, 1080p), plus an automatic poster, scrub thumbnails (one every few seconds) and the duration.
- **FR-008**: Processing MUST run one video at a time at low priority so the site stays responsive (`docs/09-ops.md`), report progress in the admin without a page refresh, retry automatically after a crash (max 3 attempts) and offer a manual **Retry** when Failed.
- **FR-009**: The original MUST be kept privately (for re-processing) and MUST never be served by the public site (constitution VI).

**Delivery**
- **FR-010**: Processed streams, posters and scrub thumbnails MUST be served by the web server with caching suited to video (segments immutable, playlists short-lived) and without passing through the application. Each asset's streams live under a random, unguessable path (not derived from its id, title or lesson); there is no per-request publish check, so a draft's stream is reachable only by someone who has its link. Originals are never served (FR-009). Deleting an asset removes its streams.
- **FR-011**: The public API MUST describe the playable video of a published lesson, masterclass, trailer or video block: provider, stream address or YouTube id, poster, duration, aspect ratio, scrub thumbnails, caption tracks (language, label, address), transcript and markers — and nothing for unpublished content.
- **FR-012**: Switching an asset's provider MUST be possible only when the target provider is available (a Ready self-hosted stream, or a YouTube id) and MUST take effect on every page using it within 10 s (cache revalidation as slice 002/003).
- **FR-012a**: An editor MUST be able to upload an original to an existing YouTube-provider asset ("Replace with upload"); it is processed like any upload while the asset keeps playing from YouTube until switched.

**Video lessons**
- **FR-013**: Lesson kind **video** MUST become authorable: a video lesson requires a video asset, and its duration is taken from the asset (recomputing course totals as in slice 003).
- **FR-014**: A video lesson MUST have **markers** (time in seconds, label), entered by pasting lines that the admin parses (formats in US2-2 and Edge Cases), sorted by time, unique times, within the video's duration; labels translatable, times synced across languages.
- **FR-015**: A video lesson MUST accept **captions** (WebVTT, one per language: English, Hindi) and a **transcript** per language (WebVTT for timed or plain text), validated on upload; transcripts are stored as text for later search (slice 010).
- **FR-016**: A video lesson MUST NOT be publishable unless its asset is Ready (YouTube assets are Ready when added).

**Player**
- **FR-017**: One player MUST serve every provider with the controls of US2-6 and the keyboard shortcuts of US2-7, hiding (not disabling) controls a provider or browser cannot support (US3-3, iOS quality).
- **FR-018**: The player MUST show marker ticks on the timeline with labels on hover/focus, a marker list (lesson page) or chapters rail (masterclass page) that seeks on activation and highlights the current marker.
- **FR-019**: The player MUST support a start time in the page link (`?t=` seconds or `XmYs`), and remember speed, caption language and volume on the device. Resume position, "Mark complete", next-lesson autoplay and the "share at current time" button are NOT part of this slice (slices 005 and 008) and MUST NOT appear as placeholders.
- **FR-020**: The player MUST meet WCAG 2.2 AA: every control keyboard-operable with an accessible name and visible focus, captions available, state changes announced, nothing autoplays with sound, reduced-motion respected.
- **FR-021**: YouTube videos MUST load nothing from YouTube until the Visitor presses play and MUST use YouTube's privacy-enhanced domain; an unavailable YouTube video shows a friendly message (US3-5).

**Pages**
- **FR-022**: The lesson page (`/courses/{course}/{lesson}`) MUST render video lessons with the player in the main column (sticky on mobile), notes (body), transcript, resources and curriculum per US2-9, keeping the slice-003 reader for articles.
- **FR-023**: The masterclass page (`/masterclass/{course}`) MUST exist per US4, with permanent redirects from `/courses/{course}` and the lesson URL, in both languages, and catalog cards linking to it directly.
- **FR-024**: A masterclass course MUST accept exactly one lesson, of kind video; the slice-003 rule keeping masterclasses non-public is replaced by the standard public rule (course + chapter + lesson live).
- **FR-025**: A course MAY have a **trailer** (video asset) shown as "Watch trailer" on its landing page.

**Block**
- **FR-026**: The **Video embed** block (#14) MUST accept either a library video or a YouTube link (existing content keeps working unchanged), with title and optional caption, render a server-side poster facade, and load the player only on press, on pages and in lesson bodies, and appear in `/dev/blocks`.

**Languages, accessibility and performance**
- **FR-027**: All new fixed strings (player controls and announcements, shortcuts help, upload and status messages shown on the public site, tab names, masterclass labels, error states) MUST exist in English and Hindi; times are formatted for the page's language.
- **FR-028**: Player code MUST load only on pages that show a video, and only after the page has rendered (poster as the visible element); the home page MUST stay within its 150 KB first-load JS budget and no CMS block may add a client component (CLAUDE.md slice-002 rule).
- **FR-029**: Lesson and masterclass pages MUST target LCP ≤ 2.5 s and CLS ≤ 0.1 on mid-range mobile over 4G (poster reserved at its aspect ratio), measured in CI.

**Operations and seed**
- **FR-030**: The upload service and video processing MUST run in the dev compose stack and CI with documented RAM/CPU cost (constitution VII); processing must not need anything outside Docker.
- **FR-031**: A seed command MUST (idempotently) create a short generated test video processed to Ready, a YouTube-provider asset, one series course with a self-hosted and a YouTube video lesson (markers, en/hi captions, transcript), and one masterclass.

### Key Entities

- **Video asset**: one video in the library; provider, status, technical facts (duration, size, dimensions, checksum), poster, scrub thumbnails, qualities, private original, optional YouTube id.
- **Upload**: an in-progress resumable transfer belonging to a staff user; becomes a video asset's original when complete; expires after 24 hours unfinished.
- **Processing job**: a background run turning an original into streams, poster and thumbnails; attempts, progress, failure reason.
- **Rendition**: one quality of a processed stream (height, bitrate).
- **Video lesson** (Lesson of kind video): a lesson with a video asset, markers, captions and transcripts.
- **Marker**: (time, label) inside a video lesson; label translatable.
- **Caption track**: a WebVTT file for one language of a lesson.
- **Transcript**: per-language text (timed or plain) of a lesson.
- **Course trailer**: an optional video asset on a course.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A 2 GB upload interrupted by a network loss of at least 60 s completes without restarting, re-sending at most one chunk (manual run recorded in validation.md; automated test with a smaller file and a simulated drop).
- **SC-002**: The processed stream of a seeded video plays, seeks, switches quality and shows captions on a real Android phone (Chrome) and a real iPhone (Safari), recorded in validation.md, and in automated Chromium and WebKit runs.
- **SC-003**: A YouTube-provider lesson plays, pauses, seeks to a marker and changes speed through the same controls as a self-hosted lesson in 100% of automated runs.
- **SC-004**: After pressing play on a mid-range phone over 4G, video starts within 3 s in 95% of tries (lab measurement with throttling); seeking to a marker resumes playback within 2 s.
- **SC-005**: On the home server class of machine (i7-4770K), a 1-hour 1080p video is Ready within 2 hours of upload completing, while the site's page response times stay within their usual budget (measured once, recorded in validation.md).
- **SC-006**: Lesson and masterclass pages score ≥ 90 in Lighthouse mobile accessibility and best practices with CLS ≤ 0.1; automated accessibility checks of the player (all controls), lesson, masterclass and video block show 0 serious or critical violations in both themes and languages; the home page stays ≤ 150 KB first-load JS.
- **SC-007**: Every keyboard shortcut of US2-7 and every player control works by keyboard alone (automated test).
- **SC-008**: Originals and unpublished lesson data are never returned by the public API or site (automated tests per endpoint and route).

## Assumptions

- The video library lives in the existing content admin at `/cms-admin/` with the slice-002 staff policy; video lessons, masterclasses and trailers use the slice-003 authoring, review and translation flow.
- Captions and transcripts are written or generated outside the platform and uploaded; automatic transcription is out of scope.
- The Bunny provider (ADR-0002) is reserved in the data but not offered; it arrives when traffic needs it.
- Resume position, "Mark complete", progress, next-lesson autoplay: slice 005. Likes and comments on lessons: slice 006 (the Comments tab is not shown yet). Share bar and "share at current time": slice 008. Transcript search: slice 010. Hero `video-bg` variant (deferred in slice 002) stays deferred: it conflicts with the home LCP/JS budgets.
- Video Q&A answers (slice 007) will reuse the video asset and player built here.
- YouTube durations: read through the YouTube player when possible, otherwise entered by the editor; no YouTube API key is required.
- Storage for originals and streams is the server's local media volume; capacity and backup of video media are covered by `docs/09-ops.md` and slice 014.

## Clarifications

### Session 2026-11-03

- Q: Must streams of unpublished videos be blocked per request, or are unguessable per-asset URLs enough? → A: Unguessable per-asset URLs, freely cacheable; no per-request check (FR-010).
- Q: Upload limit and top quality? → A: 5 GB, qualities 360p–1080p, never above the source (FR-005, FR-007).
- Defaults recorded without a question (revisit in review): Bunny provider not offered; captions and transcripts are uploaded (no auto-transcription); resume, mark complete and autoplay-next wait for 005, share-at-time for 008; Hero `video-bg` stays deferred; YouTube durations need no API key; unfinished uploads expire after 24 h; processing runs one video at a time with 3 attempts.
