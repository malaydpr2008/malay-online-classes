# Implementation Plan: Video Pipeline & Player (Slice 004)

**Branch**: `004-video-pipeline` | **Date**: 2026-11-03 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/004-video-pipeline/spec.md`

## Summary

A new `videos` app adds a video library to the content admin and makes video lessons, masterclasses, trailers and
library embeds playable in one player:
- **Library & upload:** `VideoAsset` Wagtail snippet (providers self / YouTube, Bunny reserved). Uploads go from a
  Wagtail admin page through `tus-js-client` to the existing `tusd` (50 MB chunks, auto-retry, resume after
  reload), authorised by a signed ticket checked in tusd's pre-create hook. Originals move to a private volume.
- **Processing:** a new `worker-video` (queue `video`, concurrency 1, `nice`) runs one ffmpeg pass into an fMP4
  HLS ladder 360–1080p (never above the source), an automatic poster (Wagtail image) and scrub-thumbnail sprites;
  progress and crash recovery (3 attempts) are ours; streams land in a fresh unguessable directory.
- **Delivery:** Caddy serves `/media/videos/*` with immutable segment caching (clarified: no per-request check).
  The API builds a **Playable** per published lesson / masterclass / trailer / embed.
- **Player:** our own React player (tokens, en/hi, keyboard map, a11y) over a provider interface: hls.js light
  (or native HLS on iPhone) and the YouTube IFrame API (nocookie, after the first press). Loaded on press;
  poster is the LCP element.
- **Pages:** video lessons (sticky player, Notes · Transcript · Resources · Curriculum), new
  `/masterclass/[course]` (chapters rail), embed route `/embed/video/[token]` used by block 14 and trailers via
  the existing enhance-script iframe swap (002 R16: no client components in blocks).
- **Authoring:** lesson kind video, markers paste-parser, captions/transcripts (validated WebVTT), publish guard
  until the video is Ready, masterclass = exactly one video lesson.

Decisions: [research.md](research.md) R1–R16. Clarifications: unguessable stream URLs; 5 GB limit, 360p–1080p.

## Technical Context

**Language/Version**: unchanged (Python 3.13 / Django 5.2 / Wagtail 8.1; TypeScript 5 / Next.js 16.4).

**Primary Dependencies (new)**:
- **API:** `webvtt-py` (caption/transcript validation). System `ffmpeg`/`ffprobe` (Debian) only in the new
  `video` image target. `tus-js-client` vendored as a Wagtail admin static file (pinned, no npm in the api image).
- **Web:** `hls.js` (light build, dynamically imported). YouTube IFrame API loaded at runtime (no package).

**Storage**:
- **New table:** `videos_videoasset`; courses: `courses_lessoncaption`, `courses_lessontranscript`; new columns
  `LessonPage.video_id`, `LessonPage.markers`, `CoursePage.trailer_id`.
- **Indexes:** VideoAsset (`status`), (`provider`), (`checksum_sha256`), unique `embed_token`, unique
  `tus_upload_id`; unique (lesson, language) for captions and transcripts.
- **Volumes:** new `video_originals` (api + worker-video only); streams/captions in the existing `media` volume
  under `videos/` and `captions/`.

**Testing**:
- **pytest** (`apps/api/videos/tests/`, `courses/tests/`, `cms/tests/`): markers parser table, VTT validation,
  ladder selection, ffmpeg/ffprobe command builders (pure), `process` on generated 6 s clips (1080p, 720p,
  vertical, no audio, corrupt) in the video image, status machine, stale recovery, hooks (ticket, size, type,
  idempotent finish), upload purge, permissions, API shapes (Playable, masterclass, embed, block 14 both
  providers + legacy JSON), publish guard (form, workflow, scheduled), masterclass rules and redirects, public
  rule × draft/processing assets, revalidation on ready/switch.
- **Vitest:** `parseStartTime`, `formatClock` en/hi, VTT parser, keyboard map reducer, provider contract suite
  (HLS with a fake media element, YouTube with an IFrame stub), `Player` controls a11y (roles, names, live
  region), `MarkerList`/`TranscriptPanel` seek events, `VideoBlock` render.
- **Playwright:** `video-upload.spec.ts` (admin upload, 60 s offline window, resume after reload, Failed + Retry),
  `video-player.spec.ts` (Chrome channel + WebKit: play, quality, speed, captions, markers, transcript, `?t=`, keyboard,
  preferences persisted), `video-youtube.spec.ts` (stubbed API; same controls; hidden quality/PiP; unavailable
  message), `masterclass.spec.ts` (redirects en/hi, rail seek/highlight), `video-embed.spec.ts` (block + trailer
  iframe), axe on all new routes and `/dev/blocks` (light/dark, en/hi).
- **Lighthouse:** home gated (unchanged); seeded video lesson and masterclass advisory.

**Target Platform / Project Type**: unchanged (monorepo web app + API); real-device checks on Android Chrome and
iPhone Safari (quickstart § 4).

**Performance Goals**:
- **Playback:** start ≤ 3 s after press on mid-range mobile 4G (95 %), marker seek ≤ 2 s (SC-004): 4 s segments,
  360p first level on slow links (`hls.js` `startLevel: -1` with bandwidth estimate, cap to player size).
- **Pages:** lesson/masterclass LCP ≤ 2.5 s, CLS ≤ 0.1 (poster eager, reserved ratio); added route JS ≤ 6 KB gz;
  `Player` chunk ≤ 15 KB gz (hls.js separate, on press). Home first-load JS unchanged.
- **Processing:** ≤ 2× duration for a 1080p source on the i7-4770K (SC-005); site p95 unaffected (nice, c=1).
- **API:** lesson with Playable < 100 ms warm (transcript cues ≤ ~150 KB for 2 h).

**Constraints**:
- 002 R16: no client components in CMS blocks, no new shell code (home headroom is tens of bytes).
- Builds without an API (002 R8): new routes' `generateStaticParams` return `[]`.
- Chunks ≤ 50 MB (Cloudflare body limit, constitution); originals never public (VI).
- Video tasks are long: no `acks_late`, own stale recovery (R4).

**Scale/Scope**:
- **Data:** 1 snippet, 2 orderables, 3 new page fields, 1 block extended.
- **API:** 4 staff endpoints, 2 internal hook events, 2 new public endpoints (masterclass, embed), 2 extended
  (lesson, course).
- **Web:** 2 new routes (+ 2 changed), ~12 components, ~70 i18n keys per language.
- **Ops:** 1 new container (`worker-video`), 1 new volume, Caddy + tusd config.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| # | Principle | How this slice complies | Status |
|---|---|---|---|
| I | API-first, one backend | Upload tickets, status, retry, YouTube add, Playable, masterclass and embed reads are documented `/api/v1/` endpoints used through the generated client (admin JS uses the same endpoints). Marker parsing, VTT validation, ladder choice, Ready/publish rules, masterclass rules and public paths are backend rules; the player only renders and plays | ✅ |
| II | Vertical slices | Spec → plan → tasks; US1–US5 each demoable in the dev stack (upload → watch → YouTube → masterclass → embeds) | ✅ |
| III | Test-first | pytest first for the pipeline state machine, hooks/tickets, markers parser, VTT validation, publish guard, masterclass rules and permissions; each story has an acceptance test (table below) | ✅ |
| IV | Bilingual, structured | Marker labels translatable with synced times; captions/transcripts per language; all player strings en + hi; block 14 keeps one React component | ✅ |
| V | Premium, accessible, fast | Own player on tokens with WCAG 2.2 AA (keyboard map, ARIA sliders/menus, live region, captions); poster-first LCP, player loaded on press, nothing on home; Lighthouse/axe in CI | ✅ |
| VI | Secure & private | Originals on a private volume never mounted in Caddy; uploads only with a signed ticket from 2FA staff with permission; type/size checked twice; unguessable stream paths (clarified); history/audit for every asset action | ✅ |
| VII | Self-hosted ops | One new container (`worker-video`, ≤ 2 GB, idle when not transcoding, budgeted in docs/09-ops) and one volume; everything in Docker; tusd/Caddy already present | ✅ |
| VIII | Simplicity | Wagtail snippet/choosers/history/ReferenceIndex; existing tusd; one ffmpeg pass; polling instead of websockets; embed via existing iframe swap. Own player justified below | ✅ (justified) |
| IX | Automate repetition | `/new-api-resource` for VideoAsset endpoints, `/new-cms-block` for block 14 changes; `just seed-videos`, `just video-status`; fixture clips generated by a script (`scripts/make-test-clips.sh`) | ✅ |

**Gate result:** PASS. Re-check after design: PASS, with the items in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/004-video-pipeline/
├── plan.md · research.md · data-model.md · quickstart.md · tasks.md · validation.md (at wrap-up)
├── contracts/
│   ├── videos-api.md      # staff, internal hook, Playable, lesson/course/masterclass/embed, block 14 JSON
│   ├── blocks.md          # block 14 (library + YouTube)
│   ├── web-routes.md      # routes, components, keyboard map, a11y, i18n, budgets
│   └── permissions.md     # media library roles, ticket rules, tests
└── checklists/requirements.md
```

### Source Code (changes)

```text
apps/api/
├── videos/                                    # new app
│   ├── models.py                              # VideoAsset (+ state transitions, available_providers, playable())
│   ├── youtube.py                             # youtube_id() (moved from cms/blocks/video.py, re-exported)
│   ├── markers.py · vtt.py                    # paste parser (R10); WebVTT validation + transcript parsing (R11)
│   ├── tickets.py · hooks.py                  # upload tickets; tusd pre-create / post-finish (R2, R3)
│   ├── ffmpeg.py                              # ffprobe + ladder + command builders (pure) and runner with progress
│   ├── tasks.py                               # process, recover_stale, purge_stale_uploads (queue "video")
│   ├── playable.py · serializers.py · views.py · urls.py   # contracts/videos-api.md
│   ├── wagtail_hooks.py · admin_views.py      # SnippetViewSet, upload page, YouTube page, status badges, usage
│   ├── static/videos/{tus.min.js,upload.js,youtube-add.js,status.js}
│   ├── templates/videos/admin/*.html
│   ├── management/commands/{seed_videos,video_status}.py
│   ├── migrations/0001_initial · 0002_permissions (data)
│   └── tests/
├── courses/models.py                          # lesson video/markers, LessonCaption, LessonTranscript, course trailer, masterclass rules
├── courses/forms.py                           # lesson admin form: "Paste markers", publish guard
├── courses/public.py · paths.py · redirects.py · serializers.py · views.py   # masterclass path, Playable in lesson/course, masterclass endpoint
├── courses/migrations/000N_video_lessons
├── cms/blocks/video.py                        # library source (R14)
├── core/views.py                              # UploadHookView → videos.hooks
└── config/{settings/base.py,celery.py,urls.py}   # app, task routes (video queue), beat tasks, upload settings
apps/api/Dockerfile                            # new `video` target (ffmpeg)
apps/web/src/
├── app/[locale]/courses/[course]/[lesson]/page.tsx   # video kind, masterclass redirect
├── app/[locale]/courses/[course]/page.tsx            # trailer facade, masterclass redirect
├── app/[locale]/masterclass/[course]/page.tsx        # new
├── app/[locale]/embed/video/[token]/{page.tsx,layout.tsx}   # new, minimal layout
├── components/video/*                         # contracts/web-routes.md
├── lib/video/{time,vtt}.ts · lib/courses.ts (masterclass, embed fetchers)
├── blocks/VideoBlock.tsx + fixtures           # library provider
└── messages/{en,hi}.json                      # video.*, lesson.*, masterclass.*, course.watchTrailer
infra/docker/compose.{dev,ci}.yml              # worker-video, video_originals, tusd hooks/max-size
infra/docker/caddy/Caddyfile.dev               # /media/videos/* headers + MIME, refuse listing
scripts/make-test-clips.sh                     # ffmpeg lavfi fixtures
justfile                                       # seed-videos, video-status, test clips
.github/workflows/ci.yml                       # build video image, seed_videos, advisory Lighthouse URLs
docs/                                          # 02/03/06/09 status notes, 08 (🟨/✅), ADR-0009 own player, CLAUDE.md "Video (slice 004)"
```

**Structure decision:** video assets are a domain of their own (`videos`), reused by courses now and Q&A in 007;
course-specific video fields stay in `courses`; block 14 stays in the shared block library.

## Interfaces at a glance

- `POST /api/v1/videos/upload-tickets/` → `{ticket, endpoint, chunk_size, max_size}`; tus upload to `/uploads/`.
- `GET /api/v1/videos/{id}/status/` · `POST /api/v1/videos/{id}/retry/` · `POST /api/v1/videos/youtube/`.
- `POST /api/v1/internal/uploads/hook/` (pre-create, post-finish; secret).
- `GET /api/v1/courses/{slug}/lessons/{lesson}/` → `lesson.video: Playable`; `GET /api/v1/courses/{slug}/` → `trailer`.
- `GET /api/v1/masterclasses/{slug}/` · `GET /api/v1/videos/embed/{embed_token}/`.
- Static: `/media/videos/{stream_token}/master.m3u8`, `thumbnails.vtt`; `/media/captions/{token}.vtt`.

## en/hi strings

Namespaces and keys in [contracts/web-routes.md](contracts/web-routes.md) (~70 keys per language): `video.*`
(controls, menus, shortcuts, states, announcements), `lesson.*` tabs, `masterclass.*`, `course.watchTrailer`.
Caption track labels come from the API in the page language. Times use `formatClock` with Latin digits (as
001–003). Admin-only strings (upload page, status) are English like the rest of the Wagtail admin (002).
`just i18n-check` must pass.

## Tests that prove each acceptance criterion

| Criterion | Test |
|---|---|
| Slice acceptance 1 / SC-001: 2 GB upload survives a network drop | `e2e/video-upload.spec.ts` (30 MB, 1 MB chunks in test env, 60 s offline, reload-resume, asserts offsets sent once) + manual 2 GB run (quickstart § 2) in validation.md |
| Slice acceptance 2 / SC-002: HLS plays on Android Chrome and iOS Safari | `e2e/video-player.spec.ts` Chromium + WebKit projects; manual real devices (quickstart § 4) in validation.md |
| Slice acceptance 3 / SC-003: YouTube lesson in the same UI | `e2e/video-youtube.spec.ts` (stubbed IFrame API, same assertions as self-hosted); Vitest provider contract suite; advisory real-YouTube smoke |
| US1 upload, validation, statuses, retry, originals private | pytest `test_hooks.py`, `test_tickets.py`, `test_process.py` (generated clips), `test_recovery.py`, `test_purge.py`, `test_originals_private.py` (no URL resolves; Caddy config test) |
| US2 authoring (kind, markers, captions, transcript, publish guard) | pytest `courses/tests/test_video_lessons.py`, `videos/tests/test_markers.py`, `test_vtt.py`, `test_publish_guard.py` |
| US2 player (controls, keyboard, `?t=`, tabs, transcript seek) / SC-007 | Vitest player suites; `e2e/video-player.spec.ts` keyboard-only pass |
| US3 provider switch / unavailable | pytest `test_provider_switch.py` (+ revalidation); `e2e/video-youtube.spec.ts` |
| US4 masterclass | pytest `test_masterclass.py` (rules, endpoint, paths, redirects); `e2e/masterclass.spec.ts` |
| US5 block 14, trailer, gallery | pytest `cms/tests/test_blocks_004.py`; Vitest `VideoBlock`; `e2e/video-embed.spec.ts`; gallery axe |
| SC-004 start/seek time | Playwright with CPU/network throttling on the seeded lesson (advisory, numbers in validation.md) |
| SC-005 processing time | manual measurement (quickstart § 2) in validation.md |
| SC-006 a11y + budgets | axe in e2e (all new routes, both themes/locales); CI home budget gate; Lighthouse advisory on lesson/masterclass |
| SC-008 nothing private leaks | pytest `test_public_rule_video.py` (every endpoint × draft lesson / processing asset / unpublished masterclass / original paths) |

## Performance plan

- **Lesson/masterclass:** ISR HTML; poster `<img>` from Wagtail renditions (AVIF/WebP srcset, eager,
  `fetchpriority=high`, aspect box) is the LCP element; marker list and transcript are server HTML; three small
  route-local client components; `Player` + provider `import()` on press (or on marker/transcript press).
- **HLS:** 4 s fMP4 segments, `master.m3u8` lists rungs by bandwidth; hls.js `capLevelToPlayerSize`, start from
  the bandwidth estimate; immutable segment caching at Caddy (and Cloudflare in 014).
- **YouTube:** nothing loaded until press; then IFrame API + nocookie player.
- **Embeds:** zero JS on the host page (enhance-script iframe swap); the frame loads the player.
- **Home:** untouched (no shell changes, block 14 server-only); CI budget is the authority.
- **Server:** transcode at `nice 10`, concurrency 1, 6 ffmpeg threads (leaves 2 threads for web/api/DB).

## Risks

| Risk | Mitigation |
|---|---|
| Long transcodes vs Redis visibility timeout (duplicate runs) | `acks_late=False`, own heartbeat + `recover_stale`, per-asset lock (`select_for_update` + status check) |
| YouTube `controls=0` + custom UI breaks with an IFrame API change | Provider contract tests; advisory real smoke in CI; YouTube's own controls as a fallback flag (`YOUTUBE_NATIVE_CONTROLS`) |
| iOS Safari quirks (inline playback, captions in fullscreen, PiP) | Native HLS + `<track>` on iPhone, `playsinline`; real-device checklist before merge |
| hls.js weight on slow phones | Loaded only on press, light build, separate chunk; measured in validation.md |
| Disk use (originals + ladder ≈ 2–2.5× source) | Size shown in library; delete unused assets; capacity planning in 014 (docs/09-ops) |
| tusd hooks contract (v2 JSON shape) | Hook tests use recorded tusd v2 payloads; e2e goes through real tusd |
| Draft streams reachable by link (accepted in clarification) | Tokens unrelated to ids/titles; never listed; deleting an asset removes its files |
| CI browsers lack H.264/AAC (Playwright's Chromium; possibly Linux WebKit) | Chrome channel for Chromium; codec probe + VP9 CI rendition for WebKit (R16); real iPhone check before merge |
| Wagtail admin E2E brittleness for the upload page | Stable `data-testid`s on our own admin templates |

## Complexity Tracking

| Item | Why needed | Simpler alternative rejected because |
|---|---|---|
| Own player UI over a provider interface (R6; ADR-0009 at wrap-up) | One UI for HLS and YouTube (acceptance criterion 3), en/hi labels, tokens, the specified keyboard map and a11y, ≤ 15 KB gz | Video.js 10 only reached stable around Oct 2026 (unproven, i18n/theming for Hindi unverified); Vidstack/Media Chrome folded into it; YouTube's native controls cannot show our markers/captions/shortcuts consistently |
| Separate `worker-video` container and `video` image target | ffmpeg (~300 MB) stays out of the api image; concurrency 1 + nice isolate CPU-heavy work from light jobs | Running ffmpeg in the existing worker blocks emails/revalidation behind hour-long jobs |
| Own stale-job recovery instead of Celery acks_late | Transcodes outlive Redis' visibility timeout | Raising the visibility timeout to many hours delays recovery of every task on the broker |
| Embed route + iframe for blocks and trailers (R7) | 002 R16 forbids client components in blocks (home budget) | A client component in the block adds the player to the home entry chunk (measured in 002) |
