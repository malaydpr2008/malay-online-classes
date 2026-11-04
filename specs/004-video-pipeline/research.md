# Research: Video Pipeline & Player (Slice 004)

Decisions for [plan.md](plan.md). Format per decision: Decision · Why · Rejected. Builds on
000 R (tusd, Celery, Caddy), 002 R16 (no client components in blocks) and 003 R2–R4 (public paths and rule).

## R1 · A `videos` app; the asset is a non-translatable Wagtail snippet
- **Decision:** new Django app `apps/api/videos/` with `VideoAsset` registered as a Wagtail snippet (custom
  `SnippetViewSet`: list with status badges, "Upload video" and "Add YouTube video" create views, usage tab).
  Assets are language-neutral (no `TranslatableMixin`); everything a Visitor reads in a language (title shown on
  the page, markers, captions, transcript) belongs to the lesson, block or course that uses the asset.
- **Why:** snippets give choosers, permissions, history (audit, constitution VI), ReferenceIndex usage and the
  admin UI for free (VIII). One asset is reused by lessons, blocks, trailers and later Q&A answers (slice 007).
- **Rejected:** Wagtail media add-on (`wagtailmedia`): no HLS/status/provider model, would be bent out of shape;
  a translatable asset: duplicates files per locale.

## R2 · Upload: tus-js-client in the Wagtail admin, authorised by a signed upload ticket
- **Decision:** the "Upload video" admin view loads `tus-js-client` (static admin JS, not the Next app) and uploads
  to the existing `tusd` (`/uploads/`) with `chunkSize` 50 MB (constitution "Media"), `retryDelays`
  `[0, 1s, 3s, 5s, 10s, 20s, 30s, 60s × n]` (keeps retrying for the 24 h window while the page is open), and
  `storeFingerprintForResuming` (localStorage) so picking the same file after a reload resumes it.
  Before uploading, the page calls `POST /api/v1/videos/upload-tickets/` (staff session + 2FA policy + `add`
  permission) and sends the returned ticket in tus metadata. tusd's **pre-create** hook (new) checks the ticket
  (`django.core.signing`, user id, max size, 24 h expiry), the declared size (≤ 5 GB) and extension/type; the
  **post-finish** hook (existing stub) creates the asset.
- **Why:** tusd already runs (000) and handles resumable chunking, offsets and Cloudflare's body limit. A ticket
  keeps tusd stateless about Django sessions and blocks uploads from anyone else.
- **Rejected:** forwarding cookies to the hook (couples tusd to session/CSRF details, cookies not always
  forwarded on PATCH); Uppy dashboard (heavier, its own UI and i18n); uploads through Django (body limit, workers
  blocked for minutes).
- **Expiry:** tusd keeps partial uploads; a beat task `videos.purge_stale_uploads` (hourly) deletes unfinished
  uploads older than 24 h (FR-006) by reading tusd's `.info` files on the `uploads` volume.

## R3 · Originals are moved to a private volume
- **Decision:** post-finish moves the file from `uploads` to a new `video_originals` volume
  (`/srv/video-originals/{asset_id}/{original_name}`), mounted in `api` and `worker-video` only, never in Caddy.
  Checksum (SHA-256) is computed by the worker, which then warns about duplicates.
- **Why:** constitution VI "original media is never served publicly"; mounting it nowhere public makes that
  structural, not a Caddy rule.

## R4 · Processing: one ffmpeg run → fMP4 HLS ladder; a dedicated `video` queue and worker image
- **Decision:** Celery task `videos.process(asset_id)` routed to queue `video`, consumed by a new `worker-video`
  service (`celery -Q video -c 1`, `nice -n 10`, ffmpeg `-threads 6`) built from a `video` target of the api
  Dockerfile that adds Debian `ffmpeg` (the api image stays small). Steps:
  1. `ffprobe`: refuse files with no decodable video stream (Failed, reason "not a video"); read duration,
     dimensions, rotation, audio presence.
  2. One `ffmpeg` invocation with `filter_complex` split + `var_stream_map` → HLS **fMP4** (CMAF) VOD,
     4 s segments, aligned keyframes (`-force_key_frames expr:gte(t,n_forced*2)`, `-sc_threshold 0`), H.264
     High `-preset veryfast` capped CRF (`-crf 21 -maxrate/-bufsize`), AAC 128 kb/s stereo muxed per variant.
     Ladder by the source's **shorter side**, never upscaled, capped at 1080: 360 (0.8 Mb/s), 480 (1.4),
     720 (2.8), 1080 (5.0). Output to a fresh directory `videos/{stream_token}/` with `master.m3u8`.
  3. Poster: `thumbnail` filter around 10 % (max 60 s in) → JPEG → a Wagtail `Image` in collection
     "Video posters" (gets AVIF/WebP renditions and srcset like every image), unless a custom poster is set.
  4. Scrub thumbnails: one frame every `max(5, duration/200)` s, 160 px wide, tiled 10×10 JPEG sheets +
     `thumbnails.vtt` (`#xywh=`).
  5. Atomically switch `stream_path` to the new directory, set Ready, delete the previous stream directory
     (re-processing never breaks a playing video), trigger the `cms` revalidation (002 mechanism).
- **Progress:** `ffmpeg -progress pipe:1` `out_time_us` / duration → `progress` saved at most every 5 s
  with `heartbeat_at`. The admin polls `GET /api/v1/videos/{id}/status/` every 3 s (no websockets).
- **Crash safety:** Redis visibility timeout (1 h) is shorter than long transcodes, so video tasks are
  `acks_late=False`, and recovery is ours: beat task `videos.recover_stale` (every 5 min) re-queues assets in
  Processing whose heartbeat is > 10 min old while `attempts < 3`, else marks Failed ("processing interrupted").
- **Why:** fMP4 HLS plays natively on iOS Safari and through hls.js on MSE browsers; one pass keeps decode cost
  single. `veryfast` on the i7-4770K (4C/8T) gives ≈ 1–1.5× realtime for the full ladder of a 1080p source,
  inside SC-005 (≤ 2× duration). Concurrency 1 + nice keeps the site responsive (docs/09-ops).
- **Rejected:** MPEG-TS segments (larger, no future CMAF/DASH reuse); per-rendition ffmpeg runs (decodes the
  source 4×); two-pass VBR (2× time, little gain for lecture content); a separate transcoding service (VII cost).

## R5 · Delivery: Caddy file_server under unguessable paths; cache headers by type (Clarification Q1)
- **Decision:** streams, sprites and caption files live under `/srv/media/videos/{stream_token}/` and
  `/srv/media/captions/{token}.vtt`, tokens = `secrets.token_urlsafe(16)` (128 bit), unrelated to ids, titles or
  lessons. Caddy serves `/media/videos/*` with `Cache-Control: public, max-age=31536000, immutable` for
  segments, sprites and init files and `max-age=300` for `.m3u8`, explicit MIME types (`.m3u8`
  `application/vnd.apple.mpegurl`, `.m4s` `video/iso.segment`, `.mp4` init, `.vtt` `text/vtt`), byte ranges,
  no directory listing. No per-request publish check (clarified).
- **Why:** zero app work per segment, CDN-cacheable (ADR-0002), immutable because each processing run gets a new
  directory (R4-5).
- **Rejected:** `forward_auth` per request (load and no caching); signed expiring URLs (break caching and shared
  links, little value for free courses).

## R6 · Player: our own small React player over a provider interface, hls.js lazy-loaded
- **Decision:** `apps/web/src/components/video/` — a `Player` client component with our controls (design tokens,
  next-intl labels, Hindi) driving a `Provider` interface (`load`, `play`, `pause`, `seek`, `setRate`,
  `setVolume`, `qualities`, `setQuality`, `supports{pip,quality,thumbnails}`, events `time/duration/state/
  buffering/error`). Providers:
  - **HLS:** `hls.js` (`hls.light` build: no subtitles/alt-audio/EME, which we don't need) where Media Source /
    Managed Media Source exists (Android Chrome, desktop, iPadOS 17+); native `<video src=master.m3u8>` on iPhone
    Safari (quality menu shows only "Auto", US2 edge case). Captions are `<track kind="captions">` (native
    rendering, works in iOS fullscreen); scrub thumbnails from `thumbnails.vtt`.
  - **YouTube:** IFrame Player API from `www.youtube-nocookie.com`, `controls=0 disablekb=1 rel=0 playsinline=1`,
    loaded only after the first press (FR-021); time polled every 250 ms while playing; captions drawn by our
    overlay from the lesson's VTT; quality, thumbnails and PiP hidden (US3-3); `onError` 100/101/150 →
    "video unavailable" message (US3-5).
  The poster and play button are server-rendered; the player module (and hls.js inside the HLS provider) is
  `import()`-ed on press, so it never affects LCP or other routes.
- **Why:** the roadmap names hls.js; one UI for both providers (acceptance criterion 3) needs our own controls on
  YouTube anyway; full control of i18n, tokens, keyboard map and announcements; small (target ≤ 15 KB gz for
  the player UI, hls.js loaded separately on press).
- **Rejected:** Video.js 10 (rewrite by the Vidstack/Media Chrome/Plyr teams; reached 10.0.0 stable around
  October 2026, too fresh to bet the core UX on, and its Hindi/theming story is unverified; revisit for slice
  007+). Vidstack and Media Chrome as standalone libraries (folded into Video.js 10, maintenance mode). Plyr
  (heavier, its own CSS/theme).

## R7 · Embeds (block 14, trailers) are an iframe to a Next embed route
- **Decision:** a route `/[locale]/embed/video/[token]` renders just the player for one asset (reads
  `GET /api/v1/videos/embed/{token}/`). Block 14 with a library video renders the server poster facade as a link
  to that route with `data-enhance="video"` and `data-video-src`; the **existing** 002 enhance-script `video`
  handler swaps it for an iframe on click (`allow="autoplay; fullscreen; picture-in-picture"`). Without JS or
  after client navigation, the link opens the embed page. Course trailers use the same facade. Embed responses
  send `Content-Security-Policy: frame-ancestors 'self'`.
- **Why:** 002 R16 forbids client components in blocks (they land in the home entry chunk); the iframe isolates
  the player bundle completely, and the existing handler already does exactly this for YouTube.
- **Rejected:** a separately built player bundle loaded by the shell script (second build pipeline); a client
  component in the block (breaks the home budget, measured in 002).

## R8 · Lesson and masterclass pages use route-local client components and a seek event
- **Decision:** video lessons render server-side: poster (eager, `fetchpriority="high"`, explicit aspect
  ratio → no CLS), markers list and transcript as real lists with timestamps. Three route-local client components:
  `VideoStage` (facade → `Player`), `MarkerList`, `TranscriptPanel`; they talk through `window` CustomEvents
  (`moc:video-seek`, `moc:video-time`), so pressing a marker or transcript line before the player loads loads it
  and seeks. Mobile: player `position: sticky; top: 0`, tabs *Notes · Transcript · Resources · Curriculum*
  (existing 003 tab pattern; empty tabs hidden). Article lessons keep the 003 reader unchanged.
- **Why:** course routes are not the CMS catch-all, so route-local client components are allowed (003); server
  lists keep transcript text indexable and usable without JS.

## R9 · Masterclass: own route, card paths and redirects come from the backend
- **Decision:** `GET /api/v1/masterclasses/{slug}/` returns course facts + the single lesson + playable video in
  one call. `courses.paths` returns `/masterclass/{slug}` as the public path of masterclass courses (cards,
  sitemap later, redirects). The course landing and lesson routes `permanentRedirect` masterclass courses
  (both locales). Model rule: a masterclass course allows exactly one chapter with exactly one lesson, of kind
  video (`ChapterPage`/`LessonPage.clean` + `max_count`-style check); the slice-003 "masterclass never public"
  rule in `courses.public` is removed.
- **Why:** paths and rules are backend logic (constitution I); one request per page.

## R10 · Markers: a StreamField with synced times, filled by a paste parser in the admin form
- **Decision:** `LessonPage.markers` = StreamField of `MarkerBlock(time IntegerBlock seconds, label CharBlock)`.
  wagtail-localize translates only text segments, so times stay synced and labels are translatable (FR-014). The
  lesson edit form adds a non-persisted "Paste markers" textarea; `videos/markers.py::parse(text, duration)`
  accepts `MM:SS`, `H:MM:SS`, `M:SS`, optional `[ ]`, separators `-`/`–`/`|`/`:` after the time, tabs, CRLF;
  returns markers or per-line errors (invalid, duplicate time, beyond duration, missing label). Valid input
  replaces the markers; errors become form errors, nothing saved.
- **Why:** pasting YouTube-style chapter lists is how editors already work (docs/02 § 8); keeping a structured
  field avoids re-parsing on every read.

## R11 · Captions and transcripts: synced orderables with validated WebVTT; captions double as transcript
- **Decision:** orderables on the lesson (synced across translations): `LessonCaption(language en|hi, file)` and
  `LessonTranscript(language, file)` (VTT or `.txt`). On save files are validated (`webvtt-py`, UTF-8, ≤ 2 MB;
  line number in errors), normalised, stored at `captions/{token}.vtt`, and transcripts parsed into `cues` JSON or
  `text`. If a language has no transcript, the transcript tab uses that language's caption cues. The API returns
  captions (all languages) and the transcript for the page's language (English fallback, labelled).
- **Why:** many editors will only have captions; no extra service; parsed transcript text is ready for search in
  slice 010.
- **Rejected:** storing VTT text in the page revision (bloats revisions and translation jobs).

## R12 · Provider switch and Ready rules live on the asset
- **Decision:** `VideoAsset.provider` can change only to a provider that is available (`stream_path` Ready for
  `self`, `youtube_id` for `youtube`). Switching saves a revision in history and triggers `cms` revalidation;
  every API response builds the playable from the asset at read time, so all lessons, blocks and trailers follow
  (FR-012, ≤ 10 s via 002). Publishing a video lesson whose asset is not Ready is refused by the admin form's
  Publish action. *Implementation note:* Wagtail 8 has no pre-publish hook, so workflow approvals and scheduled
  publishing are covered by the public rule instead: a video lesson is public only while its asset is playable
  (`courses.public.VISIBLE_LESSON`), so a live lesson with an unready video is never shown.
- **Why:** one place for the rule; nothing to migrate in lessons.

## R13 · YouTube durations without an API key
- **Decision:** the "Add YouTube video" admin view loads the IFrame API with the pasted id, reads `getDuration()`
  and the thumbnail into the form; the editor can type the duration if that fails. Link parsing reuses
  `cms.blocks.video.youtube_id()` (moved to `videos/youtube.py`, re-exported).
- **Rejected:** YouTube Data API (key, quota, secret to manage).

## R14 · Block 14 gains a "library" source without breaking stored content
- **Decision:** `VideoBlock.provider` choices become `library` · `youtube` (default stays `youtube`), adding
  `video` (`SnippetChooserBlock(VideoAsset, required=False)`), with block `clean()` requiring the field that
  matches the source. API representation adds `embed_url`, `poster` (rendition), `duration_seconds`.
  Existing YouTube blocks keep their JSON shape (`video_id` still present).
- **Why:** no data migration; old pages render unchanged.

## R15 · Ops cost and environments
- **Decision:** dev and CI compose get `worker-video` (image target `video`, mem limit 2 GB, `nice`), the
  `video_originals` volume, tusd `-hooks-enabled-events=pre-create,post-finish` and `-max-size` 5 GB; Caddy gets
  the `/media/videos/*` handler. Prod numbers in `docs/09-ops.md` already budget a 2–4 GB video worker.
  Default `default` worker queue is unchanged.
- **Why:** constitution VII (justify RAM/CPU): one extra container, idle except while transcoding.

## R16 · Testing video in CI
- **Decision:**
  - **Fixtures:** clips generated on the fly with `ffmpeg -f lavfi -i testsrc2/sine` (6 s; 1080p, 720p, vertical,
    no-audio variants) inside the `video` image; a truncated file for the failure path.
  - **pytest:** markers parser (table of inputs), VTT validation, ladder selection, ffmpeg command builder (pure),
    processing task on a real 6 s clip (worker image), status machine, stale recovery, hooks (ticket, size,
    type), permissions, API shapes, publish guard, public rule for masterclasses.
  - **Upload resilience (SC-001):** Playwright through the admin with `TUS_TEST_CHUNK_SIZE` = 1 MB and a 30 MB
    file; `context.setOffline(true)` for 60 s mid-upload, then online; asserts completion and that tusd received
    each offset once (tusd `/metrics` + hook payload). The real 2 GB run is manual (quickstart), recorded in
    validation.md.
  - **Codecs in CI:** Playwright's bundled Chromium ships without H.264/AAC, so the playback project uses
    `channel: "chrome"` (Google Chrome installed by `playwright install chrome`). Playwright's Linux WebKit may also
    lack H.264 (GStreamer build): the WebKit project first checks `MediaSource.isTypeSupported('video/mp4;
    codecs="avc1.64001f,mp4a.40.2"')` and, if unsupported, runs the UI/keyboard assertions against a VP9/Opus
    test rendition generated only for CI; real iPhone Safari covers H.264 on WebKit (quickstart § 4).
    *Implementation note:* simpler in practice: a `desktop-chrome` Playwright project runs the H.264 specs, and
    a WebKit build that can play neither MSE nor native HLS (Playwright's Windows WebKit) skips the playback
    assertions with a reason; no VP9 rendition is generated.
  - **Playback (SC-002/003):** Playwright Chrome (hls.js) and WebKit projects on the seeded lesson: play,
    seek, quality, speed, captions, markers, transcript, keyboard map, PiP button visibility. YouTube uses a
    stub of the IFrame API served via `page.route` (provider contract test, deterministic); one real-YouTube
    smoke runs advisory. Real Android Chrome and iPhone Safari checks are manual (quickstart § 4).
  - **Axe** on lesson (video), masterclass, embed and `/dev/blocks`, light/dark, en/hi.
- **Why:** deterministic CI without network to YouTube; the acceptance criteria that need real devices or 2 GB are
  measured once and recorded, as in slices 000–003.
