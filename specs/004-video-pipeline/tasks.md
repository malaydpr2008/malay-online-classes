---
description: "Task list for Slice 004 · Video Pipeline & Player"
---

# Tasks: Video Pipeline & Player (Slice 004)

**Input**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: **included**, written first for domain rules (constitution III): asset state machine, upload tickets and hooks, processing outputs, markers parser, VTT validation, publish guard, masterclass rules, permissions, public rule. Every story has an acceptance test.

## Format: `[ID] [P?] [Story] Description`
[P] = parallelisable (different files, no unfinished dependency). [USn] = user story from spec.md.
Use `/new-api-resource` for each new model/endpoint and `/new-cms-block` for block 14.

---

## Phase 1: Setup

- [x] T001 Add `webvtt-py` to `apps/api/pyproject.toml` (`uv lock`) and `hls.js` to `apps/web/package.json` (`pnpm install`, then `just dev-up` for the web container's `node_modules`); vendor pinned `tus-js-client` as `apps/api/videos/static/videos/tus.min.js` (licence header kept)
- [x] T002 Create the `videos` app skeleton (`apps/api/videos/{__init__,apps}.py`, `tests/`, `management/commands/`, `templates/videos/admin/`, `static/videos/`); add to `INSTALLED_APPS`; settings in `apps/api/config/settings/base.py`: `VIDEO_MAX_BYTES` (5 GiB), `VIDEO_CHUNK_BYTES` (50 MiB, env-overridable for tests), `VIDEO_ORIGINALS_ROOT` (`/srv/video-originals`), `VIDEO_LADDER`, Celery `task_routes` (`videos.tasks.process` → `video`) and beat entries (`recover_stale` 5 min, `purge_stale_uploads` hourly)
- [x] T003 [P] `apps/api/Dockerfile`: new `video` target (base + Debian `ffmpeg`, dev and prod variants); `infra/docker/compose.dev.yml` and `compose.ci.yml`: `worker-video` service (`nice -n 10 celery -A config worker -Q video -c 1`, mem limit 2 GB, healthcheck), `video_originals` volume on api + worker-video only, tusd `-hooks-enabled-events=pre-create,post-finish` and `-max-size=${TUS_MAX_SIZE:-5368709120}`
- [x] T004 [P] Caddy (`infra/docker/caddy/Caddyfile.dev`): `/media/videos/*` and `/media/captions/*` with MIME types, `immutable` for segments/init/sprites/vtt, `max-age=300` for `.m3u8`, no browse; test `core/tests/test_caddyfile.py` asserts the rules and that no Caddy volume mounts `video_originals`
- [x] T005 [P] `scripts/make-test-clips.sh` (ffmpeg lavfi: 6 s 1080p, 720p, vertical 1080×1920, no-audio, truncated/corrupt) + `justfile` recipes `test-clips`, `seed-videos`, `video-status`; pytest fixture `videos/tests/conftest.py` that generates clips once per session (skips with a clear message outside the video image)

## Phase 2: Foundational (blocks every story)

- [x] T006 `VideoAsset` per [data-model.md](data-model.md) in `apps/api/videos/models.py` (fields, constraints, `embed_token`, transitions `start_processing/mark_ready/mark_failed/retry`, `available_providers`, `is_playable`, `aspect_ratio`); `makemigrations videos`. Tests first in `videos/tests/test_models.py` (state machine incl. illegal transitions, youtube constraint, tokens unique and unrelated to id)
- [x] T007 `apps/api/videos/youtube.py` (move `youtube_id()` from `cms/blocks/video.py`, re-export there; existing block tests stay green)
- [x] T008 Data migration `videos/migrations/0002_permissions.py` per [contracts/permissions.md](contracts/permissions.md). Tests first in `videos/tests/test_permissions.py` (role × view/add/change/delete)
- [x] T009 `apps/api/videos/playable.py` (build the Playable from asset + optional lesson context: markers, captions, transcript with English fallback, poster rendition) + serializers in `videos/serializers.py`. Tests first in `videos/tests/test_playable.py` (self vs youtube shape, no original path ever, non-playable → None)
- [x] T010 Snippet registration in `apps/api/videos/wagtail_hooks.py` (`SnippetViewSet`: list columns title/provider/status badge/duration/size/poster, filters status/provider, search title, usage tab via ReferenceIndex; delete blocked when in use with the usage list). Tests in `videos/tests/test_admin.py` (list renders per role; in-use delete refused)
- [x] T011 `just gen-client` after each API task below; web `apps/web/src/lib/video/{time,vtt}.ts` (`parseStartTime`, `formatClock` en/hi, WebVTT cue and `#xywh` parser) with Vitest `tests/unit/video/{time,vtt}.test.ts`

**Checkpoint**: assets exist with permissions and admin list; Playable shape is fixed for web work.

## Phase 3: User Story 1 — Upload a large video that survives a network drop (P1) 🎯 MVP

**Goal**: staff upload resumably; videos are processed to Ready with poster, thumbnails and ladder.
**Independent test**: spec US1 independent test.

- [x] T012 [US1] `apps/api/videos/tickets.py` + `POST /api/v1/videos/upload-tickets/` (`videos/views.py`, `urls.py` mounted in `config/urls.py`). Tests first in `videos/tests/test_tickets.py` (2FA staff with add perm → 201; Reviewer/Learner → 403; too large / unsupported type → 400 codes; expiry 24 h)
- [x] T013 [US1] `apps/api/videos/hooks.py` (pre-create: ticket, size, extension; post-finish: idempotent on upload id, move to `video_originals`, create asset `uploaded`, enqueue `process`) wired from `core/views.py::UploadHookView`. Tests first in `videos/tests/test_hooks.py` with recorded tusd v2 payloads (forged/expired ticket, oversize, wrong extension → RejectUpload with status; duplicate finish → one asset; file moved, uploads dir cleaned)
- [x] T014 [US1] `apps/api/videos/ffmpeg.py`: `probe()` parsing ffprobe JSON (duration, rotation-aware size, audio), `ladder(height, width)` (shorter side, never upscaled, cap 1080), pure command builders for HLS ladder, poster and sprite, and a runner yielding progress from `-progress pipe:1`. Tests first in `videos/tests/test_ffmpeg.py` (ladder table incl. vertical and 720p sources; command snapshots; progress parsing)
- [x] T015 [US1] `apps/api/videos/tasks.py::process` (lock + status check, probe, refuse non-video, run ladder into a fresh `videos/{stream_token}/`, poster → Wagtail Image in "Video posters" unless custom, sprites + `thumbnails.vtt`, checksum + duplicate detection, atomic switch + old dir removal, `cms` revalidation, attempts and readable errors). Tests in `videos/tests/test_process.py` on generated clips (1080p → 4 rungs; 720p → 3; vertical; no audio; corrupt → failed with reason; reprocess keeps old stream until ready)
- [x] T016 [US1] `recover_stale` and `purge_stale_uploads` tasks. Tests first in `videos/tests/test_recovery.py` (stale heartbeat → requeue until 3 attempts → failed) and `test_purge.py` (unfinished > 24 h removed, finished/young kept)
- [x] T017 [US1] `GET /api/v1/videos/{id}/status/` (incl. `duplicate_of`, shown on the asset page) and `POST /api/v1/videos/{id}/retry/` (logged as `videos.retry` in history, FR-003). Tests first in `videos/tests/test_status_api.py` (perms, 409 when not retryable, progress fields, log entry)
- [x] T018 [US1] Admin upload page (`videos/admin_views.py`, `templates/videos/admin/upload.html`, `static/videos/upload.js`): ticket → tus upload (chunk size from ticket, retry delays R2, fingerprint resume, pause/resume/cancel, speed and ETA, "connection lost, retrying" state, client-side type/size precheck) → redirect to the asset with live status (`static/videos/status.js` polling every 3 s); custom poster upload on the asset edit view; `data-testid`s for E2E
- [x] T019 [US1] Test `videos/tests/test_originals_private.py` (no URL pattern or API field exposes originals; media URL for an original path → 404 through Caddy rules test)
- [x] T020 [US1] E2E `apps/web/e2e/video-upload.spec.ts` (Content Editor with 2FA; 30 MB generated file; `VIDEO_CHUNK_BYTES`=1 MB in the CI stack; offline 60 s mid-upload → completes with each offset sent once (tusd metrics/hook log); reload + same file → resumes; corrupt file → Failed + Retry visible) — slice acceptance 1 (SC-001)

**Checkpoint**: upload → Ready works end to end in the dev stack.

## Phase 4: User Story 2 — Watch a video lesson in the player (P1)

**Goal**: video lessons are authorable and play in a polished, accessible player on phones and desktops.
**Independent test**: spec US2 independent test.

- [x] T021 [US2] `apps/api/videos/markers.py::parse(text, duration)` (formats of R10, per-line errors). Tests first in `videos/tests/test_markers.py` (table: `MM:SS`, `H:MM:SS`, `[00:00]`, `-`/`–`/`|`, tabs, CRLF, duplicates, beyond duration, missing label, unsorted input)
- [x] T022 [US2] `apps/api/videos/vtt.py` (validate/normalise WebVTT ≤ 2 MB UTF-8 with line numbers; transcript parse to cues or text). Tests first in `videos/tests/test_vtt.py`
- [x] T023 [US2] Courses model changes in `apps/api/courses/models.py`: `AUTHORABLE_KINDS` + video, `LessonPage.video` (PROTECT, synced), `markers` StreamField (`MarkerBlock`), `LessonCaption`, `LessonTranscript` orderables (synced), video duration → `duration_minutes`, asset duration change → lesson/course totals; `makemigrations courses`. Tests first in `courses/tests/test_video_lessons.py` (video required for kind video; duration from asset; totals recompute; marker times synced and labels translatable via `copy_for_translation`; caption unique per language)
- [x] T024 [US2] Lesson admin form `apps/api/courses/forms.py` ("Paste markers" textarea → parser → replace markers or form errors; caption/transcript upload validation) + publish guard (admin publish action, workflow approval and scheduled publishing refuse non-playable videos with the reason). Tests first in `videos/tests/test_publish_guard.py` and `courses/tests/test_marker_paste.py`
- [x] T025 [US2] Lesson API: `lesson.video: Playable` in `courses/serializers.py`/`views.py` (captions all languages, transcript in the page language with fallback flag); public rule excludes lessons whose asset is not playable. Tests first in `courses/tests/test_lesson_api_video.py` and `test_public_rule_video.py` (SC-008: draft lesson, processing asset, failed asset, original paths absent)
- [x] T026 [P] [US2] `apps/web/src/components/video/Provider.ts` (interface) + `providers/hls.ts` (hls.js light with MSE/MMS, native fallback on iPhone, `<track>` captions, quality list, `capLevelToPlayerSize`) + contract suite `tests/unit/video/provider-contract.test.ts` (fake media element)
- [x] T027 [US2] `Player.tsx` (controls, menus speed/quality/captions, seek slider with scrub thumbnails, marker ticks, ±10 s, volume, fullscreen, PiP where supported, keyboard map from [contracts/web-routes.md](contracts/web-routes.md), `?` shortcuts dialog, live region, preferences in localStorage, `?t=` start, buffering/error states) + `video.*` strings in `apps/web/messages/{en,hi}.json`. Vitest `tests/unit/video/player.test.tsx` (roles/names, keyboard map, preferences, hidden unsupported controls)
- [x] T028 [US2] `VideoPoster` (server), `VideoStage`, `MarkerList`, `TranscriptPanel` (route-local client; `moc:video-seek`/`moc:video-time` events; seek before load loads the player) in `apps/web/src/components/video/`; Vitest for seek events and current-item highlighting
- [x] T029 [US2] Lesson route `apps/web/src/app/[locale]/courses/[course]/[lesson]/page.tsx`: video kind layout (player main column, sticky on mobile, tabs Notes · Transcript · Resources · Curriculum with empty tabs hidden, desktop transcript panel), `lesson.*` tab strings; article lessons unchanged; `lib/courses.ts` types regenerated
- [x] T030 [US2] Seed: `apps/api/videos/management/commands/seed_videos.py` (generate + process a 20 s clip synchronously, YouTube asset from `SEED_YOUTUBE_ID` setting, a series course with a self and a YouTube lesson: markers, en/hi captions, hi transcript; Hindi via `copy_for_translation`; idempotent) + CI stack runs it; test `videos/tests/test_seed.py` (twice → same counts)
- [x] T031 [US2] E2E `apps/web/e2e/video-player.spec.ts` (Google Chrome channel + WebKit projects, codec handling per research R16 — Playwright's bundled Chromium has no H.264/AAC: play, quality, speed, captions en/hi, marker tick/list seek, transcript seek and highlight, `?t=1m5s`, keyboard-only pass of every control (SC-007), preferences persist after reload, mobile viewport sticky + tabs; axe light/dark en/hi) — slice acceptance 2 automated half (SC-002)

**Checkpoint**: a seeded self-hosted video lesson plays fully in both languages.

## Phase 5: User Story 3 — YouTube provider in the same player (P1)

**Goal**: YouTube assets play through the same UI; provider switching follows everywhere.
**Independent test**: spec US3 independent test.

- [x] T032 [US3] `POST /api/v1/videos/youtube/` + admin "Add YouTube video" page (`templates/videos/admin/youtube.html`, `static/videos/youtube-add.js`: IFrame API reads duration and thumbnail → poster; manual duration fallback). Tests first in `videos/tests/test_youtube_api.py` (link forms, invalid link, ready status, poster from thumbnail mocked)
- [x] T033 [US3] Provider switch + "Replace with upload" (FR-012a: upload an original onto an existing asset; asset keeps its provider until switched) in the admin edit view and model (`switch_provider` with availability check, history log action, `cms` revalidation). Tests first in `videos/tests/test_provider_switch.py` (unavailable target refused; switch changes every Playable; revalidation called; log entry)
- [x] T034 [P] [US3] `providers/youtube.ts` (IFrame API from nocookie host after first press, `controls=0`, polling, speed, volume, error 100/101/150 → unavailable) + `CaptionOverlay.tsx`; the provider contract suite runs against an IFrame API stub
- [x] T035 [US3] E2E `apps/web/e2e/video-youtube.spec.ts` (stubbed IFrame API via `page.route`: nothing requested from YouTube before press; play/pause/marker seek/speed through our controls; quality/thumbnails/PiP hidden; unavailable message; same layout as the self lesson) + advisory real-YouTube smoke (`test.fixme` unless `E2E_REAL_YOUTUBE=1`) — slice acceptance 3 (SC-003)

**Checkpoint**: all three slice acceptance criteria have automated coverage (MVP done).

## Phase 6: User Story 4 — Masterclass page (P2)

**Goal**: masterclass courses become public on their own cinematic page.
**Independent test**: spec US4 independent test.

- [x] T036 [US4] Masterclass rules in `courses/models.py` (exactly one chapter and one video lesson; admin help text) and `courses/public.py` (remove "never public"); `courses/paths.py` returns `/masterclass/{slug}`; redirects for course and lesson URLs; `GET /api/v1/masterclasses/{slug}/`. Tests first in `courses/tests/test_masterclass.py` (rules, endpoint 200/404, card path, redirect resolve en/hi, renames create masterclass-path redirects)
- [x] T037 [US4] Route `apps/web/src/app/[locale]/masterclass/[course]/page.tsx` (hero player, `ChaptersRail` with current highlight, notes, transcript, resources, instructors, facts, metadata + alternates) + `masterclass.*` strings; course landing and lesson routes `permanentRedirect` masterclass courses; seed adds a masterclass (T030 extension)
- [x] T038 [US4] E2E `apps/web/e2e/masterclass.spec.ts` (`/courses/{slug}` and lesson URL → 308 in en/hi; catalog card links directly; rail seek + highlight; axe)

## Phase 7: User Story 5 — Video embed block and trailers (P2)

**Goal**: library videos embed anywhere without JS cost on the host page; courses get trailers.
**Independent test**: spec US5 independent test.

- [ ] T039 [US5] `GET /api/v1/videos/embed/{embed_token}/` (playable only when referenced by published content) and route `apps/web/src/app/[locale]/embed/video/[token]/{layout,page}.tsx` (minimal layout, `frame-ancestors 'self'`, noindex, `autoplay=1` support). Tests first in `videos/tests/test_embed_api.py` (unreferenced/draft-only → 404)
- [ ] T040 [US5] Block 14 via `/new-cms-block`: `library` source in `apps/api/cms/blocks/video.py` (R14, `clean()` rules, API fields) and `apps/web/src/blocks/VideoBlock.tsx` (poster facade link to the embed route with `data-enhance="video"`; duration badge) + `/dev/blocks` fixtures. Tests first in `cms/tests/test_blocks_004.py` (both providers, legacy YouTube JSON unchanged, non-playable library video refused at publish); Vitest `VideoBlock`
- [ ] T041 [US5] Course trailer: `CoursePage.trailer` (migration in T023's batch or its own), `trailer: Playable` in the course API, "Watch trailer" facade on `apps/web/src/app/[locale]/courses/[course]/page.tsx` + `course.watchTrailer` strings. Tests in `courses/tests/test_course_api_trailer.py`
- [ ] T042 [US5] E2E `apps/web/e2e/video-embed.spec.ts` (page block → click → iframe plays; lesson-body block; trailer; no-JS opens the embed page) and gallery axe in `cms-blocks.spec.ts`; CI home budget job green (no change to the home entry chunk)

## Phase 8: Polish & cross-cutting

- [ ] T043 [P] `/ui-review` on a video lesson, the masterclass page, the embed and `/dev/blocks` (en/hi, light/dark, mobile/desktop); fix findings
- [ ] T044 [P] CI (`.github/workflows/ci.yml`): build the `video` image, run `seed_videos` in the CI stack, Lighthouse advisory URLs for the seeded video lesson and masterclass; throttled start/seek timing script for SC-004 (advisory output)
- [ ] T045 [P] Docs: `docs/02-course-structure.md` (video lessons, markers, captions/transcript fallback, masterclass rule), `docs/03-domain-model.md` (videos as built), `docs/06-cms-blocks.md` (block 14 library source; Hero video-bg still deferred), `docs/09-ops.md` (worker-video, volumes, disk ≈ 2–2.5× source), `docs/04-roles-permissions.md` (media library as built), ADR `docs/adr/0009-own-video-player.md`, `CLAUDE.md` "Video (slice 004)" section (videos app, Playable, embed route, seek events, `just seed-videos`)
- [ ] T046 Run [quickstart.md](quickstart.md): manual 2 GB upload with interruption (SC-001), real Android Chrome and iPhone Safari (SC-002), processing time (SC-005); record `specs/004-video-pipeline/validation.md` (SC-001…SC-008, CI budgets); set slice 004 ✅ in `docs/08-slice-roadmap.md` (done by `/slice-wrapup`)

---

## Dependencies & order
- **Setup → Foundational (T006–T011) → US1 (MVP start) → US2 → US3.** US2's API (T023–T025) needs only Foundational; its seed (T030) needs US1's processing (T015). US3 needs the player (T027) and provider interface (T026).
- **US4** needs US2 (lesson video, player components). **US5** needs Foundational + Player (T027); T041 reuses T039's facade.
- **Slice acceptance:** T020 (1), T031 (2, automated) + T046 (devices), T035 (3).
- **Parallel:** T003 ∥ T004 ∥ T005; T014 ∥ T012; T021 ∥ T022; T026 ∥ T034 (providers) once the interface exists; web work (T026–T029) can run against [contracts/videos-api.md](contracts/videos-api.md) while the API lands.
- **Budget gates:** home first-load JS job must stay green after T040 (block) and any change to the enhance script.

## Parallel example (US2)
```
T021 markers ∥ T022 vtt  → T023 models → T024 form/guard → T025 API
T026 hls provider ∥ T027 player (against the contract) → T028 stage/lists → T029 route → T031 e2e
```

## Implementation strategy
1. **MVP** = Setup + Foundational + US1 + US2 + US3 (all P1): the three acceptance criteria are met.
2. Then US4 (masterclass) and US5 (block 14 + trailer), each demoable; then polish and wrap-up.
3. After each story: `just verify --fast` (and `just verify` when it has E2E), commit `feat: … (004 USx)`.

## Notes
- Deferred by design: resume position, mark complete, next autoplay (005); comments tab (006); Q&A video answers reuse this slice (007); share at current time (008); transcript search (010); Bunny provider, automatic transcription, Hero `video-bg`, Instructor "own" media access (later).
- Never commit generated clips or media; fixtures are generated by `scripts/make-test-clips.sh`.
