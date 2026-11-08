# Research: YouTube Playlist Sync (Slice 007a)

Decisions for [plan.md](plan.md). Format as in `specs/000-foundation/research.md`: Decision · Rationale · Alternatives.

## Check-first items (roadmap)

### C1 · Does an API key read unlisted playlists and videos?
- **Found (2026-11-08):** Google's `playlistItems.list` reference doesn't say. It documents only `403 playlistItemsNotAccessible` ("not properly authorized"). Community reports say an API key reads an unlisted playlist by id and `videos.list` returns unlisted videos by id. Nothing official.
- **Decision:** support public and unlisted; treat 403/404 on the playlist as "can't be read" with a plain message (FR-003).
- **Live check (2026-11-08, owner's key, T036):** `just yt-check` on the owner's **unlisted** playlist "Table Tennis" (16 public videos) read the playlist (`status.privacyStatus: unlisted`), all 16 items and all 16 videos, 0 unavailable, **3 units**. A key probe with a made-up playlist id came back "not found" (the `unreadable` message), not "key rejected". **Confirmed: an API key reads unlisted playlists.**
- **Alternatives:** OAuth with the channel owner's account. It reads private playlists, but it needs a consent screen, token storage and refresh, and scope verification. It's out of scope (spec).

### C2 · Key setup without a card
- **Found:** default allowance 10,000 units/day per project; secondary sources agree that creating a project, enabling "YouTube Data API v3" and creating an API key needs no billing account. More quota can't be bought (an audit form only), and several projects to multiply quota break the terms.
- **Decision:** `docs/09-ops.md` gets the steps: create a project → enable YouTube Data API v3 → create an API key → restrict it to that API (and to the server's IP in prod) → put it in `.env` as `YOUTUBE_API_KEY`. Confirm "no card asked" in the live check.
- **Live check (2026-11-08):** the owner created the key and enabled the API without trouble; no billing was reported. The key works from the dev stack (calls above).

### C3 · Hindi titles and YouTube translations
- **Found:** `videos.list` `part=localizations` returns `localizations.{lang}.title/description` when the owner added translations in YouTube Studio; `hl=hi` fills `snippet.localized` (falls back to the default language). Whether a key may read `localizations` isn't stated (it isn't listed as owner-only).
- **Decision:** request `localizations` and use `localizations.hi` only (never `snippet.localized`, whose fallback is English text that would look Hindi-sourced). Use it once to create a lesson's first Hindi draft (clarification Q2). If the part is refused or empty, continue without Hindi and note it once in the run log (US5 scenario 4).
- **Live check (2026-11-08):** the key may read `localizations`: it came back for all 16 videos of the owner's playlist and for the public demo video (`aqz-KE-bpKQ`, `en` only). None had a Hindi translation ("with Hindi: 0"), so the Hindi prefill is exercised by tests only until a channel adds Hindi in YouTube Studio.

## Design decisions

### R1 · Where the code lives
- **Decision:** a new app `apps/api/ytsync/` (models, YouTube client, sync service, admin views, tasks). `videos` gains one field and `courses` gains one field and one rule.
- **Rationale:** the sync is a separate concern with its own models and failure modes. Keeping it out of `videos` keeps 004's pipeline readable. It mirrors `qa` (007).
- **Alternatives:** inside `videos/` (too crowded); inside `courses/` (mixes editing with an external integration).

### R2 · HTTP client and test double
- **Decision:** `requests` (already installed via django-allauth; declared explicitly in `pyproject.toml`, so nothing new is installed), behind `ytsync.client.YouTubeClient` with three methods: `playlist`, `playlist_items` (paged), `videos` (≤ 50 ids). Tests use `responses` (already a dev dependency) with JSON fixtures under `ytsync/tests/fixtures/`. Dev and CI use `FixtureTransport`, which is turned on by `YOUTUBE_FIXTURES_DIR`; it can't be set in prod settings (a test asserts this). It reads the same fixtures, so seeds and E2E work without a key.
- **Alternatives:** `google-api-python-client` (a heavy dependency for three GET calls; VIII); `httpx` (not installed).

### R3 · Calls, parts and units per sync
| Call | Part | Per | Units |
|---|---|---|---|
| `playlists.list?id=` | `snippet,status` | playlist (title, privacy, readable?) | 1 |
| `playlistItems.list?playlistId=&maxResults=50` | `snippet,contentDetails,status` | page of 50 | 1 |
| `videos.list?id=…(≤50)` | `snippet,contentDetails,status,localizations` | 50 videos | 1 |
- A 200-video playlist costs 1 + 4 + 4 = **9 units**; 10 such playlists cost **90/day** (0.9 % of 10,000; SC-003 ≤ 100). The client counts units per call and writes the total to `SyncRun.units`.
- **Ceiling:** `YOUTUBE_DAILY_UNIT_CEILING = 2000`, counted over `SyncRun` rows in the current **Pacific** day (YouTube resets its quota at midnight Pacific time). A run that would cross the ceiling doesn't start, and a problem is opened (FR-017).
- **Alternatives:** ETag `If-None-Match`. The docs don't say that a 304 saves quota, and the cost is already tiny, so we don't use it.

### R4 · What counts as unavailable
- **Decision:** a playlist entry's video is **unavailable** when `videos.list` doesn't return it (deleted or private), or `status.privacyStatus == "private"`, or `status.uploadStatus != "processed"`, or `status.embeddable == false`, or `contentDetails.regionRestriction` blocks `IN` (or doesn't allow it). Unavailable sets `VideoAsset.youtube_available = False`, and `is_playable` then excludes the YouTube provider, so 004's playable rule hides the lesson everywhere the video is used (lessons, blocks, masterclasses).
- **Upcoming live or premiere** (`snippet.liveBroadcastContent == "upcoming"`, or no duration): skipped. No lesson is created yet, and an existing one isn't changed.
- **Alternatives:** a new `Status.UNAVAILABLE` in the pipeline state machine. Rejected: Status describes our processing, and a self-hosted stream of the same asset may still play.

### R5 · "Left the playlist" hides one lesson, not the video
- **Decision:** `SyncedItem.state = left`. `courses.public.VISIBLE_LESSON` gains `~Q(translation_key__in=<keys of left items>)` (a subquery), so the lesson and its Hindi version are hidden while the video stays playable elsewhere. "Keep on the website" sets `state = kept` (detached, public again). If the video returns to the playlist, the state goes back to `present`.
- **Rationale:** the same video may sit in another playlist or a block. Unpublishing would take publishing away from the website (ownership rule), and "Keep" would then have to republish.
- **Alternatives:** unpublish the lesson (breaks ownership and loses "was published"); delete it (destructive).

### R6 · Writing YouTube-owned fields to live pages without publishing drafts
- **Decision:** `ytsync.writer.apply(lesson, changes)`:
  1. If the lesson **has no unpublished changes**: set the fields, `save_revision(user=None, log_action="ytsync.update")`, and publish that revision if the page is live (Wagtail's normal publish, which fires the existing `cms` revalidation and totals signals).
  2. If it **has unpublished changes**: update the **live** row's fields with `LessonPage.objects.filter(pk).update(...)`, *and* copy the changes into a new revision built from the latest revision (`latest_revision.as_object()` → set fields → `save_revision`, not published). One explicit `revalidate.schedule()` is sent per run when any live row changed.
  - The slug never changes (FR-008). Page history shows the user "YouTube sync" (a `log()` entry with `user=None` and `data={"source": "youtube"}`).
- **Alternatives:** always save and publish the latest revision (publishes the editor's draft: forbidden by US2 scenario 2).

### R7 · Lesson order inside a chapter
- **Decision (as built):** after creates, for each chapter holding synced lessons of the link, synced lessons take the slots synced lessons hold now, in playlist order; lessons the sync doesn't own keep their exact positions (a new lesson is appended, so its slot is the last). Move only the pages whose position differs (`page.move(target, "right"|"first-child")`), inside the run's transaction. An unchanged order makes zero moves (SC-005).
- **Rationale:** tree order is the lesson order (`order_by("path")`). Moving the minimum keeps revisions and the audit log quiet.

### R8 · Transactions and concurrency
- **Decision:** fetch everything from YouTube first (no DB writes), then apply in one `transaction.atomic()` per playlist (FR-019). A per-playlist lock (`cache.add("ytsync:lock:{id}", …, timeout=600)` on Redis DB 3) makes a second run of the same playlist skip, with outcome `skipped`. "Sync now" is limited per playlist by `last_manual_at + 60 s` (FR-017).
- **Alternatives:** `select_for_update` held across HTTP calls (long transactions).

### R9 · Change detection
- **Decision:** `SyncedItem.snapshot` stores the last applied YouTube fields (title, description, thumbnail URL, duration, available, position, hi title/description). Only differing fields are written. An identical playlist writes only `last_synced_at` and the `SyncRun` row: no revisions and no revalidation (SC-005).

### R10 · Creating a lesson and its video
- **Decision:** reuse `VideoAsset` by `youtube_id` (any provider; add the YouTube id if missing) or create one with `provider=youtube, status=ready, duration_seconds` from ISO-8601 `contentDetails.duration` (a small parser, tested). The poster is downloaded from the best thumbnail (`maxres` → `standard` → `high`) by the existing `fetch_youtube_poster` pattern, extended to take a URL; `poster_is_custom` stays False and the poster field is read-only while synced (FR-009, ADR-0012). Lessons are created with `chapter.add_child(LessonPage(live=False, kind=video, …))`, then `save_revision()`, and are never published. The slug is `slugify(title)`, made unique with `-2`, `-3`… using `lesson_slug_error`, falling back to the video id for non-Latin titles.
- **Adoption (US1 scenario 4):** a lesson under the link's course whose video has the same `youtube_id`, and that no other link's item already owns, is linked instead of created. If another link owns it, a separate lesson is created in this link's chapter (edge case "same video in two playlists").

### R11 · Hindi prefill
- **Decision (as built):** only when the English lesson has **no** `hi` page and its chapter has one, and YouTube returned `localizations.hi.title`. The lesson is copied into Hindi with `copy_for_translation` (as `cms.site_setup.ensure_translation` does for seeds), given YouTube's Hindi title and description, and saved as a **draft revision** (never published). `SyncedItem.hi_prefilled = True` stops any later use, and so does an existing Hindi version made on the site. If the chapter has no Hindi version, the next sync tries again; this costs no units, because the data is already fetched.
- **Verified (T017):** wagtail-localize never marks translations out of date by itself. An editor presses "Sync translated pages" on the English page (`TranslationSource.update_from_db`), for a sync edit exactly as for a manual one. FR-021 therefore needs no extra code; the sync only guarantees it never writes Hindi.
- **Alternatives:** wagtail-localize `Translation` + `StringTranslation` segments. They would lock the Hindi page to the translation editor and need segment bookkeeping for two fields. The copy is simpler and gives an ordinary Hindi draft (VIII).

### R12 · About this video
- **Decision:** a new `LessonPage.about_video` `TextField(blank=True, default="")`, translatable (wagtail-localize extracts it; `default=""` per the CMS rule). It's read-only in the admin while synced. The lesson API adds `about_video: string`. The web renders it in a server component `AboutVideo`: paragraphs split on blank lines, with `https?://` URLs turned into `<a rel="nofollow ugc noopener">`. Everything else is text, because React escapes it (FR-020). It's placed above the notes body on desktop and in the Notes tab on mobile.

### R13 · Alerts
- **Decision:** `SyncProblem` rows (kinds: `unavailable`, `left_playlist`, `playlist_unreadable`, `key_rejected`, `ceiling_reached`, `hindi_unreadable`[log only, no email]). A problem opens when first seen, and the `ytsync.notify_problem` task emails it once (`alerted_at`) through `accounts.tasks.send_email` with bilingual `.txt` templates in the recipient's language. Recipients are the link's `linked_by` if still active staff, otherwise every Admin. Key and ceiling problems go to Admins. A problem closes (`cleared_at`) when it's no longer seen, without email.

### R14 · Schedule
- **Decision:** beat entry `ytsync-daily` at `crontab(hour=22, minute=0)` UTC = 03:30 IST. It runs `ytsync.sync_all`, which enqueues `ytsync.sync_playlist(link_id, trigger="daily")` one by one on the default queue. Nothing runs without a key.

### R15 · Admin UI
- **Decision:** a Wagtail admin menu item "YouTube sync" (`ytsync/admin_views.py`, like 004's Videos admin): a list of links (course/chapter, playlist title, last sync, summary, open problems), units today / ceiling, "Link a playlist" form (playlist URL + course or chapter chooser + landing chapter), and per-link "Sync now", "Unlink" and run history. Per-item actions: "Keep on the website" and "Bring back". The lesson edit view gets a `SyncedLessonPanel` (playlist, state, open problem), and the title and `about_video` fields are disabled in `LessonPageForm` while synced. Permissions are model permissions on `PlaylistLink` (`view/add/change/delete`), granted in `site_setup` to Content Editor, Reviewer and Admin. Admin screens are English, like the rest of the CMS admin (as in 007); email and the public "About this video" label are bilingual.
