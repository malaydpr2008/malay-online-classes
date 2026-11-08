# Implementation Plan: YouTube Playlist Sync (Slice 007a)

**Branch**: `007a-youtube-playlist-sync` | **Date**: 2026-11-08 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/007a-youtube-playlist-sync/spec.md`

## Summary

An Editor links a YouTube playlist to a series course or chapter. A daily Celery job (and "Sync now") reads the playlist through the YouTube Data API with a server key. New videos become draft video lessons. YouTube-owned fields (English title, "About this video", poster, duration, order within a chapter) are written to live and draft versions without publishing the editor's drafts. Unavailable videos and videos that left the playlist are hidden through the existing public rule, and the Editor is emailed once. Hindi is the website's own, prefilled once from YouTube's Hindi text when the site has no Hindi version yet.

A new `ytsync` app holds `PlaylistLink`, `SyncedItem`, `SyncRun` and `SyncProblem`, a three-method YouTube client (R2), the sync service and the admin screens. `VideoAsset` gains `youtube_available`; `LessonPage` gains `about_video`. The public web change is one server component on the lesson page.

## Technical Context

**Language/Version**: Python 3.13, TypeScript strict

**Primary Dependencies**: Django 5.2, DRF, drf-spectacular, Wagtail 8.1, wagtail-localize, Celery (beat), `requests` (already installed through django-allauth; now declared), `responses` (dev, already present); Next.js 16, next-intl. **Nothing new is installed.**

**Storage**: PostgreSQL (hub DB): 4 new tables, 1 column on `videos_videoasset`, 1 on `courses_lessonpage`. Redis DB 3: per-playlist lock.

**Testing**: pytest (+ `responses`, JSON fixtures), Vitest, Playwright + axe, Lighthouse CI

**Target Platform**: Docker on the Windows dev PC; home Ubuntu server later

**Project Type**: Web application (`apps/api`, `apps/web`, `packages/api-client`)

**Performance Goals**: a sync of 200 unchanged videos < 30 s, with 0 revisions and 0 revalidations (SC-005); ≤ 9 units per 200-video playlist (R3)

**Constraints**: home JS ≤ 153,600 B; LCP ≤ 2.0 s; CLS ≤ 0.1; no client code added to public pages; YouTube key only in env; read-only YouTube access

**Scale/Scope**: 6 user stories, 24 functional requirements, 1 new app, 4 models, 2 changed models, 1 changed public endpoint field, 7 admin routes, 1 beat task, 3 management commands, 2 bilingual emails, 1 web component

## Constitution Check

*Gate: passed before Phase 0, re-checked after Phase 1 design.*

| Principle | How this slice complies | Status |
|---|---|---|
| I. API-first | The only public change, `about_video`, is in OpenAPI ([contract](contracts/site-api.md)). Hiding rules live in `courses.public` and `is_playable`, and the web doesn't re-implement them. Admin features are Wagtail admin views, like 004's Videos admin | ✅ |
| II. Vertical slices | Spec Kit flow; branch = spec folder; demoable with `just seed-ytsync` and fixture variants | ✅ |
| III. Test-first | The client, ISO durations, unavailability, ordering, live/draft writes, states, alerts, quota and permissions are each tested with the code; every acceptance criterion maps to tests (below) | ✅ |
| IV. Bilingual, structured | Hindi is website-owned and untouched by the sync. The Hindi prefill goes through wagtail-localize segments (R11). "About this video" and the emails exist in en + hi | ✅ |
| V. Premium, accessible, fast | One server component with tokens; axe on the lesson page; budgets below | ✅ |
| VI. Secure, private | Key in env only, never shown; read-only API; fixture transport can't run in prod (test); descriptions shown as text with `rel="nofollow ugc noopener"` links; admin under the staff 2FA policy; audit log for every sync write; no personal data sent to YouTube | ✅ |
| VII. Self-hosted | No new service: one beat entry and tasks on the default worker; ~9 units and a few seconds per playlist per day | ✅ |
| VIII. Simplicity | `requests` for three GETs instead of Google's client; a field plus a subquery instead of a new status; tree moves only when needed | ✅ |
| IX. Automate | `/new-api-resource ytsync PlaylistLink` for models, permissions and tests; `just yt-sync`, `just yt-check`, `just seed-ytsync`; fixtures reusable by E2E | ✅ |

Post-design re-check: no new violations.

## Project Structure

### Documentation

```text
specs/007a-youtube-playlist-sync/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md
├── contracts/youtube-api.md · contracts/site-api.md
├── checklists/requirements.md
└── validation.md          (at wrap-up)
```

### Source Code

```text
apps/api/
├── ytsync/                          # NEW
│   ├── models.py                    # PlaylistLink, SyncedItem, SyncRun, SyncProblem
│   ├── client.py                    # YouTubeClient, YouTubeError, unit counting, FixtureTransport (R2, R3)
│   ├── parse.py                     # playlist id from links, ISO-8601 durations, availability (R4)
│   ├── sync.py                      # fetch → plan → apply in one transaction (R8, R9)
│   ├── writer.py                    # live/draft field writes (R6), lesson create/adopt (R10), order (R7)
│   ├── hindi.py                     # first Hindi draft via wagtail-localize (R11)
│   ├── services.py                  # link, unlink, sync_now, keep, bring_back (rules + audit)
│   ├── problems.py · tasks.py       # open/clear problems, notify_problem, sync_all, sync_playlist, prune
│   ├── signals.py                   # lesson deleted → deleted_on_site
│   ├── admin_views.py · wagtail_hooks.py · panels.py · forms.py   # R15
│   ├── site_setup.py                # group permissions
│   ├── templates/ytsync/admin/*.html · templates/ytsync/email/problem_{subject,message}.{en,hi}.txt
│   ├── management/commands/{ytsync,ytsync_check,seed_ytsync}.py
│   └── tests/ (+ fixtures/)
├── videos/models.py · signals.py · playable.py · tasks.py   # youtube_available; poster from URL
├── courses/models.py · public.py · api.py · forms           # about_video; VISIBLE_LESSON; read-only when synced
├── config/settings/{base,dev,ci,prod}.py                     # app, key, ceiling, beat, fixtures (not prod)
└── pyproject.toml                                            # requests declared

apps/web/src/
├── components/courses/AboutVideo.tsx         # server component (R12)
├── app/[locale]/courses/[course]/[lesson]/page.tsx   # renders AboutVideo above notes
└── messages/{en,hi}.json                      # lesson.aboutVideo

apps/web/e2e/ytsync-lesson.spec.ts · justfile · scripts/lcp-compare.sh (lesson URL unchanged)
docs/{02,03,04,09}, docs/adr/0013-youtube-playlist-sync.md, CLAUDE.md, .env.example
```

**Structure Decision**: a separate `ytsync` app (R1). `videos` and `courses` change only at their existing extension points (playable, public rule, lesson fields).

## Performance budgets

| Budget | How it holds |
|---|---|
| Home JS ≤ 150 KB | No change to the shell, blocks or home. CI (or the backup gate) decides |
| Lesson page LCP ≤ 2.0 s, CLS ≤ 0.1 | `AboutVideo` is server-rendered text below the player; no client code; it sits in the existing Notes area, so nothing above the fold moves. `lcp-compare` on a synced lesson |
| Public reads | `VISIBLE_LESSON` gains one indexed subquery (`ytsync_synceditem(state, lesson_key)`); query counts in the existing course and lesson tests stay asserted |
| Sync | Fetch outside the transaction; diff before writes; 200 unchanged videos < 30 s with 0 revisions (test) |
| Worker | Daily total ≈ seconds; default queue; no effect on `worker-video` |

## en/hi strings

Public (namespace `lesson`; `just i18n-check`):

| Key | English | Hindi |
|---|---|---|
| `aboutVideo` | About this video | इस वीडियो के बारे में |

Emails (`ytsync/templates/ytsync/email/`), in the recipient's language:

| Kind | Subject (en / hi) | Body (summary) |
|---|---|---|
| `unavailable` | A video in "{course}" is unavailable on YouTube / "{course}" का एक वीडियो YouTube पर उपलब्ध नहीं है | Lesson title, reason (deleted, private, not embeddable, blocked in India), "Hidden from the website until it's back", admin link |
| `left_playlist` | A video left the playlist for "{course}" / "{course}" की प्लेलिस्ट से एक वीडियो हटाया गया | Lesson title; hidden; "Keep on the website" or delete in the admin |
| `playlist_unreadable` | We can't read the YouTube playlist "{playlist}" / हम YouTube प्लेलिस्ट "{playlist}" नहीं पढ़ पा रहे | "Make it public or unlisted"; nothing changed on the site |
| `key_rejected` | YouTube sync stopped: the API key was rejected / YouTube सिंक रुक गया: API key अस्वीकार हुई | For Admins: check `YOUTUBE_API_KEY`; site unchanged |
| `ceiling_reached` | YouTube sync paused for today / YouTube सिंक आज के लिए रोका गया | For Admins: units used, resumes tomorrow |

Admin screens are English, like the rest of the CMS admin (FR-022).

## API endpoints

[contracts/site-api.md](contracts/site-api.md): the lesson endpoint gains `about_video` (OpenAPI, `just gen-client`), plus 7 admin routes under `/cms-admin/youtube-sync/`. [contracts/youtube-api.md](contracts/youtube-api.md) lists the three YouTube calls, parts, units and the error mapping.

## Tests that prove each acceptance criterion

| Criterion | Tests |
|---|---|
| **Roadmap: a title edited on YouTube updates on the site after the next sync** / US2 / SC-001 | `ytsync/tests/test_sync_updates.py`: title and description change on a live lesson with no draft → published revision, by "YouTube sync", slug unchanged; with an editor draft → live row and new draft revision both updated, draft's other edits unpublished; revalidation scheduled once; Hindi title untouched and the translation marked out of date. `e2e/ytsync-lesson.spec.ts`: seeded lesson → run `yt-sync --fixtures-variant v2` (CI step) → page shows the new title and About text |
| **Roadmap: a new playlist video appears as a draft** / US1 / SC-002 | `test_sync_create.py`: 3 fixtures → 3 draft lessons in order, durations, posters from the best thumbnail, not public, totals unchanged; course link → landing chapter, fallbacks (first chapter, "New videos" draft chapter); adoption of an existing lesson with the same video; reuse of a library video; upcoming live skipped; long titles shortened; non-Latin title → slug from video id. `test_link.py`: link forms, invalid/unreadable/duplicate/non-series refused, course vs chapter links exclusive |
| **Roadmap: a daily sync stays well inside the free quota** / US4 / SC-003 | `test_quota.py`: units per call counted; 200-video playlist = 9 units; volume 10 × 200 ≤ 100 units (number recorded); ceiling stops runs and opens one problem; Pacific-day reset; 60 s "Sync now" limit; lock skips concurrent runs. `test_client.py`: error mapping per row of the contract, retries, timeouts, fixture transport refused in prod settings |
| US3 unavailable / left / SC-004 | `test_availability.py`: each R4 rule → `youtube_available=False`, lesson hidden from `public_lessons`, totals recomputed, one email, no repeat, comes back without email; left → hidden via `VISIBLE_LESSON` (en and hi), Keep → public, return to playlist → present |
| Order (FR-010) | `test_order.py`: reorder; non-synced anchors; lesson moved to another chapter stays; unchanged order → 0 moves |
| SC-005 no-op sync | `test_sync_noop.py`: second identical run → 0 revisions, 0 revalidations, 0 audit entries, < 30 s for 200 items |
| US5 Hindi prefill | `test_hindi.py`: prefill creates an unpublished hi draft via wagtail-localize with YouTube's Hindi; never again once it exists; chapter without hi → retried later; `localizations` missing → `hindi_unreadable` logged, no email |
| US6 unlink / FR-013 | `test_services.py`: unlink keeps lessons editable and untouched later; deleted lesson → `deleted_on_site`, not recreated; Bring back → recreated as draft |
| FR-009 / FR-016 admin | `test_admin.py`: permissions per role (Editor, Reviewer, Admin allowed; Instructor, Learner 403/redirect); title, About and poster read-only when synced; list, detail, Sync now, Keep, Bring back views; key status shown, key never rendered |
| FR-020 / FR-021a About this video | `courses/tests/test_lesson_api.py`: `about_video` en, hi and fallback. Vitest `AboutVideo.test.tsx`: paragraphs, URLs → safe links, markup shown as text, nothing rendered when empty. axe in the E2E spec, both themes and languages |
| FR-014 emails | `test_problems.py`: recipients (linker; Admins as fallback and for key/ceiling), language, once per problem, clears silently |
| FR-018 key | `test_settings.py`: no key and no fixtures → linking and syncing off with the message; `.env.example` lists `YOUTUBE_API_KEY` empty |
| SC-007 budgets | CI Lighthouse and home JS budget; or `just lcp-compare` on the backup gate |
| Live check C1–C3 | Manual, `just yt-check`, recorded in `research.md` before merge (clarification Q4) |

## Complexity Tracking

| Addition | Why needed | Simpler alternative rejected because |
|---|---|---|
| Live/draft dual write (R6) | US2 scenario 2: sync must update live pages without publishing the editor's draft | Publishing the latest revision would publish unreviewed edits |
| `VISIBLE_LESSON` subquery (R5) | "Left the playlist" hides one lesson while the video plays elsewhere | Unpublishing takes publishing away from the website and loses "was published" |

## CI cost

No new workflows. One new E2E spec, plus one CI step that runs the fixture sync variant before it, in the single `full-ci` run for this slice on the `dev-pc` runner. If it can't run, the backup gate applies (constitution 1.2.0). The live YouTube check never runs in CI.
