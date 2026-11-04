# Quickstart: Video Pipeline & Player (Slice 004)

Validation guide for the slice acceptance: "a 2 GB upload survives a network interruption, the HLS output plays
on Android Chrome and iOS Safari, and a YouTube provider lesson plays in the same UI". Shapes:
[contracts/](contracts/); model: [data-model.md](data-model.md).

## Prerequisites
- Dev stack up with the video worker: `just dev-up` (starts `worker-video`), `just migrate`, `just seed-cms`,
  `just seed-courses`, `just seed-videos` (generates and processes a 20 s test clip, adds a YouTube asset, a video
  series course and a masterclass).
- A staff account with the Admin role and TOTP (`manage.py grant_role`, `just totp <secret>`), and one with
  Content Editor.
- `just video-status` lists assets with status/progress (wraps a management command).

## 1 · Seeded playback (fast check)
1. `http://127.0.0.1:8080/courses/{seeded-video-course}/{self-lesson}` → poster at once; press play.
2. Check: speed menu, quality menu (Auto + 360p/480p/720p), captions en/hi, marker ticks and marker list,
   scrub thumbnails, transcript tab seeks, `?t=1m5s` start, keyboard map (`?` opens the list), PiP.
3. Same course, YouTube lesson → same controls; quality/thumbnails/PiP hidden.
4. `/masterclass/{seeded-masterclass}` and `/hi/...`; `/courses/{seeded-masterclass}` → 308 to the masterclass.
5. API: `curl "http://127.0.0.1:8080/api/v1/courses/{course}/lessons/{lesson}/?locale=hi" | jq .lesson.video`.

## 2 · Upload 2 GB with an interruption (SC-001 — manual, record in validation.md)
1. Make a ~2 GB file: `ffmpeg -f lavfi -i testsrc2=size=1920x1080:rate=30 -f lavfi -i sine -t 3000 -c:v libx264
   -b:v 5M -c:a aac big.mp4` (or a real recording).
2. As Content Editor: `/cms-admin/` → Videos → Upload video → pick the file.
3. At ~40 %, disconnect Wi-Fi / disable the network adapter for ≥ 60 s; the page shows "connection lost,
   retrying"; reconnect. Expected: continues from the last chunk (offset never goes back by more than one chunk;
   check tusd logs), completes, status Processing with progress, then Ready.
4. Reload the page mid-upload once on a second run and pick the same file → resumes.
5. Record: file size, interruption length, re-sent bytes, upload time, processing time (SC-005 on the dev PC;
   prod measurement in slice 014).

## 3 · Author a video lesson (US2)
1. Add a video lesson to a series course, choose the uploaded video.
2. Paste markers:
   ```
   00:00 Introduction
   02:15 - Definitions
   [10:40] Worked example
   1:02:00 Summary
   ```
   Expected: last line refused if beyond the duration; others saved sorted.
3. Upload `captions-en.vtt`, `captions-hi.vtt`; transcript only for Hindi (English falls back to captions).
4. Try to publish while the video is Processing (another upload) → refused with the reason.
5. Publish, translate to Hindi (marker labels), publish → lesson page in both languages within 10 s.

## 4 · Real devices (SC-002 — manual, record in validation.md)
Expose the dev stack on the LAN (`DEV_BIND_IP=0.0.0.0 just dev-up`, open `http://<pc-ip>:8080`):
- **Android, Chrome:** play, quality switch, captions, seek by marker, fullscreen, PiP (home button).
- **iPhone, Safari:** play inline, captions (also in fullscreen), seek by marker, transcript seek, PiP.
Record device, OS and browser versions and any issue.

## 5 · Provider switch and embeds (US3-4, US5)
1. On the seeded YouTube asset, upload the original via "Replace with upload"; when Ready switch provider to
   self-hosted → the YouTube lesson plays HLS within 10 s, markers/captions unchanged.
2. Add a Video embed block (library video) to a standard page → poster, click → plays in the frame.
3. Add a trailer to a course → "Watch trailer" plays.
4. `/dev/blocks` → Video embed variants in all themes.

## 6 · Automated
`just verify` (pytest incl. processing of generated clips in the video image, Vitest player/provider contract,
Playwright: `video-upload.spec.ts` with offline window, `video-player.spec.ts` Chromium + WebKit,
`video-youtube.spec.ts` (stubbed IFrame API), `masterclass.spec.ts`, axe; CI Lighthouse on home (gate) and the
seeded video lesson + masterclass (advisory)).
