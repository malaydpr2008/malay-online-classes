# Validation Record: Video Pipeline & Player (Slice 004)

## Summary: success criteria (2026-11-04)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 large upload survives a drop | 2 GB, ≥ 60 s loss, re-send ≤ 1 chunk | **Manual (dev stack, real tusd):** 1,919,605,252-byte (1.92 GB) 1080p file through `scripts/tus-resume-check.sh`: connection cut mid-chunk at 41 % (offset 786,432,000), 60 s pause, resumed from the server's offset; **re-sent 26,214,400 B (½ chunk)**, 253 s of transfer; the asset was created by the post-finish hook and processed. **Automated:** `video-upload.spec.ts`: 30 MB in 1 MB chunks through the admin page, 20 s offline window (60 s in the manual run) → completes, no chunk accepted twice; reload + same file resumes (first accepted offset > 0); broken file → Failed + Retry; PDF refused before upload | ✅ (file 1.92 GB, not 2.0) |
| SC-002 HLS plays on Android Chrome and iOS Safari | real devices + automated Chromium/WebKit | **Automated:** `video-player.spec.ts` in Google Chrome (H.264): menus (speed, quality 360/480/720 + Auto, captions en/hi), marker and transcript seek, marker press before play, `?t=`, keyboard map, preferences, Hindi, axe. Playwright's Windows WebKit has neither MSE nor native HLS, so its playback tests skip with a reason (Linux CI WebKit may run them). **Real devices: not yet done** | ⚠️ real-device check pending (Maintainer, quickstart § 4) |
| SC-003 YouTube lesson in the same UI | 100 % of automated runs | `video-youtube.spec.ts` (stubbed IFrame API; desktop Chromium + mobile WebKit): nothing requested from YouTube before a press; privacy-enhanced host; speed, marker seek, pause, mute through our controls; quality/PiP hidden; error 150 → "not available" message. Provider contract unit test (`video-youtube.test.ts`) | ✅ |
| SC-004 start ≤ 3 s, marker seek ≤ 2 s | lab, throttled | Player E2E: playback starts and marker seeks land within Playwright's default waits on the CI stack; throttled lab numbers not measured separately. The player and hls.js are prefetched when the page is idle, so a press does not wait for code | ⚠️ throttled measurement not taken |
| SC-005 processing ≤ 2× duration; site responsive | i7-4770K | **Dev PC (faster than the home server):** 3,200 s 1080p source → Ready in **31.5 min (0.59× duration)**, 4 qualities, 1 attempt, `worker-video` ≈ 690 % CPU at `nice 10`, memory peak ≈ 1.6 GiB of its 2 GiB limit. During the transcode the production build (CI stack) answered lesson, masterclass, catalog and home in **25–100 ms**. Home-server timing belongs to slice 014 | ⚠️ server timing pending (slice 014) |
| SC-006 a11y + budgets | 0 serious/critical; Lighthouse; home JS unchanged | axe: video lesson (en/hi), open player, masterclass (en/hi), `/dev/blocks` incl. both Video embed variants: **0 serious/critical** after one fix (marker/transcript buttons: accessible name now equals the visible text, WCAG 2.5.3). No shell or block client code added (embeds use the existing iframe swap). CI Lighthouse (PR #20): home `/` perf 0.99, LCP 0.92 s, CLS 0, scripts **152,639 B** (≤ 153,600); video lesson (advisory) perf **0.99**, LCP **2.19 s**, CLS **0**; masterclass (advisory) perf **0.97**, LCP **1.71 s**, CLS **0**; all gated legs green | ✅ |
| SC-007 every shortcut and control by keyboard | automated | `video-player.spec.ts` keyboard test (K, L, J, 5, M, >, C, ?, Esc, Space; Tab reaches Pause, ±10 s, Seek, Full screen) and `video-player.test.tsx` (keyboard map, menus, live region) | ✅ |
| SC-008 nothing private leaks | every endpoint | `test_originals_private.py` (no route, Caddy never mounts the originals volume), `test_playable.py`, `test_lesson_api_video.py` (draft, processing, failed), `test_masterclass.py`, `test_embed_api.py` (unreferenced/draft-only → 404), `test_hooks.py` (forged/expired tickets, path traversal) | ✅ |

**Test totals:** API **693** pytest (videos 120+: models, tickets, hooks, ffmpeg builders, processing of generated
clips, recovery, purge, status/retry, admin, YouTube, provider switch, embed, seed; courses: video lessons, lesson API,
masterclass; Ruff, mypy, `makemigrations --check` clean; OpenAPI validates with `--fail-on-warn`); web **299** Vitest
(video libs, labels ↔ messages, player with a fake provider, YouTube provider contract, blocks); Playwright **196**
on the CI stack (`just verify`: 195 passed in the full run plus the resume test after its fix; 56 skipped by design).

## Constitution re-check (after implementation)
- **I:** uploads, status, retry, YouTube, Playable, masterclass and embed data are `/api/v1/` endpoints in OpenAPI
  and the generated client; marker parsing, VTT validation, ladder choice, publish/public rules and paths are backend.
- **II:** spec → clarify (2 answers) → plan → tasks → analyze → 5 stories, one commit each → polish.
- **III:** tests first for the state machine, tickets/hooks, parser, VTT, publish rule, masterclass rules; an acceptance test per story.
- **IV:** marker labels translatable with synced times; captions/transcripts per language; ~75 new keys per language, en = hi.
- **V:** poster-first pages, player loaded off the critical path, video tokens in the AA contrast test, axe on every new page.
- **VI:** private originals volume; signed upload tickets for 2FA staff; history for create/edit/retry/switch.
- **VII:** one new container (`worker-video`, ≤ 2 GB) and one volume, both in Docker. **VIII:** Wagtail snippets,
  ReferenceIndex, existing tusd and iframe swap; own player justified (ADR-0009). **IX:** `just seed-videos`,
  `just video-status`, `just test-clips`, `scripts/tus-resume-check.sh`.

**PASS**, with the real-device playback check (SC-002) and the home-server timing (SC-005, slice 014) open.

## Quickstart results
| Story | Check | Result |
|---|---|---|
| US1 | upload page, resume after drop and reload, status/Retry, poster/thumbnails/ladder, originals private | ✅ E2E + manual 1.92 GB run |
| US2 | video lesson authoring (paste markers, captions, transcript, publish guard); player controls, keyboard, `?t=`, tabs, transcript seek, Hindi | ✅ pytest + E2E (Chrome) + screenshots (light/dark, 360/1280 px) |
| US3 | YouTube add page, same controls, hidden quality/PiP, unavailable message, provider switch / replace with upload | ✅ pytest + E2E (stub) |
| US4 | masterclass rules, redirects en/hi, card path, chapters rail | ✅ pytest + E2E |
| US5 | library Video embed block, trailer, embed page framed only by us, no-JS fallback | ✅ pytest + Vitest + E2E |

## Decisions and known issues
- **Bugs found and fixed on the way:** tusd could not write the shared `uploads` volume (uid mismatch since slice 000;
  the hook was a stub until now) → api user pinned to uid 999 and tusd runs as it; ffmpeg wrote fMP4 init copies into
  the worker's working directory → runs inside the output folder; Next's link prefetch preloaded a YouTube thumbnail on
  other pages → the lesson poster never falls back to YouTube's CDN (FR-021).
- **Publish guard** (research R12 note): Wagtail 8 has no pre-publish hook, so the admin form refuses Publish and the
  public rule hides any video lesson whose video is not playable (covers workflows and scheduled publishing).
- **WebKit playback in CI** (research R16 note): no VP9 rendition; WebKit builds without HLS skip playback tests.
- The slice-002 YouTube **embed block** still shows YouTube's thumbnail when no poster is uploaded (002 decision); the
  lesson and masterclass pages do not. Revisit with slice 008 (sharing/privacy).
- **Next 16 duplicate `Location`:** an uncached (ISR MISS) `permanentRedirect()` sends the header twice and Safari
  joins the values into a broken URL. Masterclass redirects now happen in the proxy (`lib/masterclass-redirect.ts`,
  one header); slice 003's rename redirects (`resolveRedirect` → `permanentRedirect`) still have the issue on a cold
  cache: fix at the edge in slice 014 (or when Next fixes it).
- `worker-video` peaked at ≈ 1.6 of 2 GiB on a 1080p ladder; raise the limit if 4K sources appear.
