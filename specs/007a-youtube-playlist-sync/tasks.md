# Tasks: YouTube Playlist Sync (Slice 007a)

**Input**: `specs/007a-youtube-playlist-sync/` (spec, plan, research, data-model, contracts, quickstart)

**Tests**: required by constitution III and the plan's acceptance table. Domain tests are written before or alongside the code.

**Format**: `- [ ] Tnnn [P] [USx] description with path`. `[P]` means it can run in parallel (different files, no unfinished dependency).

## Phase 1: Setup

- [X] T001 Create the `ytsync` app (`apps/api/ytsync/`, `tests/`, `tests/fixtures/`, `conftest.py` clearing the cache) and register it in `apps/api/config/settings/base.py`; add settings `YOUTUBE_API_KEY` (env, default ""), `YOUTUBE_DAILY_UNIT_CEILING = 2000`, `YOUTUBE_FIXTURES_DIR` / `YOUTUBE_FIXTURES_VARIANT` (dev and ci settings only; prod sets both to None), and the beat entry `ytsync-daily` `crontab(hour=22, minute=0)` (03:30 IST); declare `requests` in `apps/api/pyproject.toml`; add `YOUTUBE_API_KEY=` to `.env.example`
- [X] T002 [P] Add `lesson.aboutVideo` ("About this video" / "इस वीडियो के बारे में") to `apps/web/messages/en.json` and `hi.json`
- [X] T003 [P] Write the JSON fixtures in `apps/api/ytsync/fixtures/` (shipped in the image for CI seeds) per `contracts/youtube-api.md`: playlist `PLmocDemo01` (3 videos, one with `localizations.hi`), variants `v2` (4th video; video 1 title and description edited), `v3` (video 2 private: absent from `videos`), `v4` (video 3 gone from the playlist), `v5` (Hindi edited on YouTube); plus error bodies (`keyInvalid`, `quotaExceeded`, `playlistItemsNotAccessible`, `playlistNotFound`)

## Phase 2: Foundational (blocks all stories)

- [X] T004 Use `/new-api-resource ytsync PlaylistLink` (models, permissions and tests only; no public endpoints) to add `PlaylistLink`, `SyncedItem`, `SyncRun`, `SyncProblem` exactly per `data-model.md` (e.g. `playlist_id` char(64) unique `^[A-Za-z0-9_-]{10,64}$`; CheckConstraint "exactly one of `course`/`chapter`"; `SyncedItem` unique `(link, youtube_id)`, `state` in `present · left · kept · deleted_on_site`, index `(state, lesson_key)`; `SyncProblem` partial unique `(link, item, kind)` where `cleared_at IS NULL`) in `apps/api/ytsync/models.py` with a migration; model permissions granted to Super Admin, Admin, Content Editor, Reviewer by migration `ytsync/0002_grant_playlist_permissions.py` (the qa pattern)
- [X] T005 Add `VideoAsset.youtube_available` (bool, default True) in `apps/api/videos/models.py`: `available_providers` omits `youtube` when False; add it to `WATCHED` in `apps/api/videos/signals.py`; migration; tests in `apps/api/videos/tests/test_models.py` (YouTube asset not playable, self stream still playable)
- [X] T006 Add `LessonPage.about_video` `TextField(blank=True, default="")` (translatable) in `apps/api/courses/models.py`, its panel, the lesson API field `about_video` in `apps/api/courses/api.py` (+ serializer), migration, `just gen-client`; tests in `apps/api/courses/tests/` for en, hi and fallback
- [X] T007 [P] Write `apps/api/ytsync/tests/test_parse.py` and implement `apps/api/ytsync/parse.py`: playlist id from `youtube.com/playlist?list=`, watch links with `list=`, bare ids (refuse `WL`, `LL`, mixes `RD…`); ISO-8601 durations (`PT15M33S`, `PT1H2M`, `P1DT2H`, `P0D` → None); availability rules R4 (missing, private, not processed, not embeddable, region block of `IN`, upcoming live)
- [X] T008 [P] Write `apps/api/ytsync/tests/test_client.py` and implement `apps/api/ytsync/client.py`: `YouTubeClient.playlist/playlist_items/videos` with `requests` (timeout 10 s, 2 retries on 5xx/timeout), unit counting per call, `YouTubeError.kind` mapping per the contract table, `FixtureTransport` (reads `{dir}/{method}/{id}[.page{n}].json` with variant overrides); a test asserts prod settings can't enable fixtures
- [X] T009 Add `apps/api/ytsync/management/commands/seed_ytsync.py` (idempotent, refused in production; course `physics-on-youtube`, series, one chapter linked to `PLmocDemo`, first sync through fixtures, lesson 1 published) and the recipes `just seed-ytsync`, `just yt-sync` (`manage.py ytsync [--link ID] [--fixtures-variant V]`) in `justfile`

**Checkpoint**: models migrate; the client reads fixtures. Run `just verify --fast`.

## Phase 3: User Story 1 - Link a playlist, get draft lessons (P1) 🎯 MVP

**Goal**: new playlist videos become draft lessons. **Independent test**: link a 3-video fixture to a chapter → 3 drafts in order, none public.

- [X] T010 [P] [US1] Write `apps/api/ytsync/tests/test_link.py`: chapter and course links; landing chapter default; invalid link, unreadable playlist (403/404/0 items), duplicate playlist (message names where it's linked), non-series course, course link vs chapter links exclusive, no key → refused with message
- [X] T011 [P] [US1] Write `apps/api/ytsync/tests/test_sync_create.py`: drafts in playlist order with title, `about_video`, duration, poster from `maxres → standard → high`; never published; totals unchanged; course link → landing chapter → first chapter → "New videos" draft chapter; adopt an existing lesson using the same `youtube_id` unless another link owns it; reuse a library video; upcoming live skipped; title > max length shortened with "…" (full title on the video); non-Latin title → slug from the video id; slug uniqueness via `lesson_slug_error`
- [X] T012 [US1] Implement `apps/api/ytsync/services.py` `link(user, url, course|chapter, landing_chapter)` (readability check: 1 unit, recorded as a `SyncRun` with trigger `link`) and `unlink` stub; then enqueue the first sync
- [X] T013 [US1] Implement fetch and plan in `apps/api/ytsync/sync.py` (all YouTube reads first, then a pure diff against `SyncedItem.snapshot`, R8/R9) and lesson/video creation and adoption in `apps/api/ytsync/writer.py` (R10); extend `apps/api/videos/tasks.py` `fetch_youtube_poster` to take a thumbnail URL
- [X] T014 [US1] Implement tasks `sync_playlist(link_id, trigger, user_id=None)` (Redis lock `ytsync:lock:{id}` 600 s → `skipped`; one `transaction.atomic()` for apply; `SyncRun` row; `last_*` fields) and `sync_all` in `apps/api/ytsync/tasks.py`; the `ytsync` management command
- [X] T015 [US1] Build the admin per R15 in `apps/api/ytsync/{admin_views,forms,wagtail_hooks}.py` and `templates/ytsync/admin/`: "YouTube sync" menu item, list (course/chapter, playlist title, last sync, summary, open problems, units today / ceiling, key status), "Link a playlist" form with page choosers, detail page with items and the last 20 runs; routes per `contracts/site-api.md`
- [X] T016 [US1] Write `apps/api/ytsync/tests/test_admin.py` (part 1): permissions per role (Editor, Reviewer, Admin allowed; Instructor and Learner refused), link form errors shown, the key is never rendered

**Checkpoint**: `just seed-ytsync` shows 3 lessons; `just verify --fast`; commit `feat: link playlists and import draft lessons (007a US1)`.

## Phase 4: User Story 2 - A change on YouTube reaches the website (P1) 🎯 MVP

**Goal**: YouTube-owned fields and order follow YouTube. **Independent test**: variant `v2` → the live lesson shows the new title and About text; Hindi untouched.

- [X] T017 [P] [US2] First confirm how wagtail-localize marks a translation out of date and record it in `research.md` R11; then write `apps/api/ytsync/tests/test_sync_updates.py`: live lesson without draft → published revision by "YouTube sync" (log entry `user=None`, `data.source="youtube"`); with an editor draft → live row and a new draft revision both updated, the draft's other edits stay unpublished; slug unchanged; one `revalidate.schedule()` per run; poster replaced when the thumbnail URL changes; duration follows; Hindi title untouched and the translation marked out of date
- [X] T018 [P] [US2] Write `apps/api/ytsync/tests/test_order.py` and `test_sync_noop.py`: reorder; non-synced lessons anchored; a lesson moved to another chapter stays; unchanged → 0 moves; a second identical run → 0 revisions, 0 revalidations, 0 audit entries, < 30 s for 200 items
- [X] T019 [US2] Implement the live/draft write (R6) and the minimal-move order (R7) in `apps/api/ytsync/writer.py`, wired into `sync.apply`
- [X] T020 [US2] Make YouTube-owned fields read-only while synced: `title` and `about_video` disabled in `LessonPageForm` (`apps/api/courses/models.py`) with help text "Managed by YouTube; edit it on YouTube"; the poster read-only in the Videos admin (`apps/api/videos/admin_views.py`/`admin_panels.py`); `SyncedLessonPanel` in `apps/api/ytsync/panels.py` (playlist, state, open problem) on the lesson edit view; "Sync now" view with the 60 s limit; tests in `test_admin.py` (part 2)
- [X] T021 [P] [US2] Build `apps/web/src/components/courses/AboutVideo.tsx` (server component: paragraphs on blank lines, `https?://` URLs → `<a rel="nofollow ugc noopener">`, rest as text; renders nothing when empty) with `AboutVideo.test.tsx`; render it above the notes body in `apps/web/src/app/[locale]/courses/[course]/[lesson]/page.tsx` (desktop and the mobile Notes tab) with `t("aboutVideo")`
- [X] T022 [US2] Write `apps/web/e2e/ytsync-lesson.spec.ts`: the seeded synced lesson shows "About this video" in en and hi; a draft synced lesson is 404; axe in both themes; `seed_ytsync` added to the compose.ci.yml api start and the Lighthouse job (the title update after a sync is proven by `test_sync_updates.py`, since the E2E runs from the host)

**Checkpoint**: `just verify` (has E2E); commit `feat: sync YouTube titles, descriptions, posters and order (007a US2)`.

## Phase 5: User Story 3 - Videos that disappear are handled safely (P1)

**Goal**: unavailable or removed videos are hidden and alerted once. **Independent test**: variant `v3` → hidden, one email; back → shown, no email.

- [X] T023 [P] [US3] Write `apps/api/ytsync/tests/test_availability.py`: each R4 rule → `youtube_available=False`, lesson out of `public_lessons` (en and hi), totals recomputed, comes back by itself; left playlist → hidden by `VISIBLE_LESSON` while the video still plays in a block; "Keep on the website" → public again and never touched; back in the playlist → `present`
- [X] T024 [P] [US3] Write `apps/api/ytsync/tests/test_problems.py`: open once per `(link, item, kind)`; one email to the linker in their language, Admins when the linker is gone or not staff; no repeat on later syncs; cleared silently
- [X] T025 [US3] Extend `VISIBLE_LESSON` in `apps/api/courses/public.py` with `~Q(translation_key__in=<lesson_key of left items>)`; keep existing query-count assertions green
- [X] T026 [US3] Implement availability and left/kept transitions in `apps/api/ytsync/sync.py`, `apps/api/ytsync/problems.py` (open/clear) and the `notify_problem` task with bilingual templates `apps/api/ytsync/templates/ytsync/email/problem_{subject,message}.{en,hi}.txt` (kinds per the plan table) through `accounts.tasks.send_email`; "Keep on the website" service and admin action; totals recompute and revalidation for left/kept changes

**Checkpoint**: `just verify --fast`; commit `feat: hide and alert on unavailable or removed videos (007a US3)`.

## Phase 6: User Story 4 - Inside the quota, visible and safe (P2)

**Goal**: the daily sync is cheap, bounded and reported. **Independent test**: 10 × 200 recorded videos ≤ 100 units; ceiling and bad key handled.

- [X] T027 [P] [US4] Write `apps/api/ytsync/tests/test_quota.py`: 200-video playlist = 9 units; volume 10 × 200 ≤ 100 units (print the number for `validation.md`); Pacific-day sum; ceiling stops new runs and opens one `ceiling_reached`; `quotaExceeded` from YouTube does the same; `key_rejected` stops the run, alerts Admins once, changes nothing; 5xx after retries → `error`, retried next run, alert only after 3 runs in a row; a 600-video playlist pages fully (13 units); the lock skips a concurrent run; a failure mid-apply rolls the playlist back (FR-019)
- [X] T028 [US4] Implement the ceiling, the key and ceiling problems, and run pruning (90 days) in `apps/api/ytsync/tasks.py`; units today and key status on the admin list; "No YouTube key set" disables linking and syncing (FR-018)
- [X] T029 [US4] Add `apps/api/ytsync/management/commands/ytsync_check.py` and `just yt-check URL` (live: readability, item count, privacy statuses, `localizations` present?, units used; refuses to run on fixtures)

**Checkpoint**: `just verify --fast`; commit `feat: quota ceiling, key checks and sync reporting (007a US4)`.

## Phase 7: User Story 5 - Hindi stays the website's own (P2)

**Goal**: Hindi is never overwritten; prefilled once. **Independent test**: the fixture video with `localizations.hi` → a Hindi draft; variant `v5` → site Hindi unchanged.

- [X] T030 [P] [US5] Write `apps/api/ytsync/tests/test_hindi.py`: prefill creates an unpublished hi draft through wagtail-localize with YouTube's Hindi title and About text; `hi_prefilled` set; never again once a Hindi version exists; chapter without hi → retried next sync; `localizations` refused or empty → `hindi_unreadable` logged once, no email
- [X] T031 [US5] Implement `apps/api/ytsync/hindi.py` (R11) and call it at the end of `sync.apply`

**Checkpoint**: `just verify --fast`; commit `feat: prefill Hindi drafts from YouTube translations (007a US5)`.

## Phase 8: User Story 6 - Unlink, delete, bring back (P3)

**Goal**: the website can take ownership back. **Independent test**: unlink → lessons stay and become editable.

- [X] T032 [P] [US6] Write `apps/api/ytsync/tests/test_services.py`: unlink deletes items, lessons stay public and editable, later syncs ignore them; deleting a synced lesson → `deleted_on_site`, not recreated; "Bring back" → recreated as a draft at the next sync
- [X] T033 [US6] Implement `unlink`, the page-delete signal in `apps/api/ytsync/signals.py`, "Bring back", and the unlink confirm and item actions in the admin

**Checkpoint**: `just verify --fast`; commit `feat: unlink playlists and bring back lessons (007a US6)`.

## Phase 9: Polish & cross-cutting

- [X] T034 [P] Write `docs/adr/0013-youtube-playlist-sync.md` (ownership table, read-only key, hide-not-unpublish, live/draft write) and update `docs/02-course-structure.md` (synced lessons, About this video), `docs/03-domain-model.md`, `docs/04-roles-permissions.md` (YouTube sync rows), `docs/09-ops.md` (key setup without a card, restriction, quota, beat time); resolve ADR-0012's poster review item
- [X] T035 [P] Add a "YouTube sync (slice 007a)" section to `CLAUDE.md` (app map, ownership rule, fixtures, recipes)
- [ ] T036 Live check with the owner's key (clarification Q4): `just yt-check` on an unlisted playlist with a Hindi-translated video; record C1–C3 results in `research.md`; if unlisted can't be read, adjust the link-form message and spec assumption
- [ ] T037 Run `/ui-review` on a synced lesson page (en/hi, both themes, mobile Notes tab) and `just lcp-compare`
- [ ] T038 Run quickstart steps 1–7 in the dev stack and record units per sync, the 200-video sync time and the results in `specs/007a-youtube-playlist-sync/validation.md` (format of `specs/005-learner-progress/validation.md`)

## Dependencies

- Phase 2 blocks everything. US1 needs Phase 2. US2 needs US1 (synced lessons). US3 needs US1 and touches `courses.public`. US4 needs US1 (runs). US5 needs US1. US6 needs US1. Phase 9 follows all; T036 needs the owner's key and blocks merge, not implementation.
- After each story: `just verify --fast` (`just verify` when it has E2E), commit `feat: … (007a USx)`.

## Parallel examples

- Phase 1: T002 and T003 alongside T001.
- Phase 2: T007 and T008 in parallel after T004.
- US1: T010 and T011 (tests) together; then T012 → T013 → T014; T015/T016 after T012.
- US2: T017, T018 and T021 in parallel; then T019, T020, T022.
- US3: T023 and T024 together; then T025, T026.

## Implementation strategy

MVP = US1 + US2 (the first two acceptance criteria). US3 makes it safe to leave on, and US4 proves the third criterion. US5 and US6 complete the ownership rule. Each story ends with green checks and a commit.

## Requirement coverage

| Requirements | Tasks |
|---|---|
| FR-001–003 | T004, T010, T012, T015 |
| FR-004–005 | T001, T011, T013, T014 |
| FR-006–010 | T017–T020 |
| FR-011–013 | T005, T023, T025, T026, T032, T033 |
| FR-014–016 | T015, T020, T024, T026, T028 |
| FR-017–019 | T008, T014, T027, T028 |
| FR-020, FR-021a | T006, T021, T022 |
| FR-021 | T017, T030, T031 |
| FR-022 | T002, T026 |
| FR-023 | T004, T016 |
| SC-001 | T017, T022 |
| SC-002 | T011 |
| SC-003 | T027, T038 |
| SC-004 | T023, T024 |
| SC-005 | T018 |
| SC-006 | T038 |
| SC-007 | T037, CI |

## Phase 10: Convergence

- [X] T039 Open a silent `hindi_unreadable` problem (logged once, never emailed) when no video in a run comes back with `localizations`, clear it when some do, and show it on the link page per US5/AC4 (partial)
