# ADR-0009 · Our own video player over a provider interface
- **Status:** Accepted · 2026-11-04 (slice 004). YouTube part replaced by [ADR-0012](0012-youtube-own-player.md): this now covers self-hosted video.

## Context
Videos are self-hosted HLS or YouTube (ADR-0002), and both must play in the same UI with chapter
markers, our captions, a transcript, a keyboard map, Hindi labels and the design tokens. The home page
has almost no JavaScript headroom, and CMS blocks may not contain client components (002 R16).
Video.js 10 (the rewrite by the Vidstack, Media Chrome and Plyr teams) reached stable only around
October 2026.

## Decision
A small React player (`apps/web/src/components/video/`) drives a `Provider` interface with two
implementations: hls.js (light build) or native HLS for self-hosted streams, and the YouTube IFrame
API (privacy-enhanced host, loaded only after a press) for YouTube. The player is route-local and
loaded after the page renders (poster first). Blocks and trailers play it inside `/embed/video/{token}`
through the existing shell-script iframe swap, so no page outside the course routes ships player code.

## Consequences
+ One UI for both providers; full control of a11y, i18n and tokens; the player chunk stays small and
  hls.js loads only for self-hosted videos.
+ Provider switching (YouTube ↔ self-hosted) needs no lesson changes.
− We maintain the controls ourselves (covered by unit tests with a fake provider, a YouTube API stub
  and Playwright in Google Chrome and WebKit).
− Playwright's bundled Chromium cannot decode H.264, so playback E2E runs in Google Chrome; real
  Android Chrome and iPhone Safari are checked by hand before each video-related release.
− Revisit Video.js 10 when it has a proven track record (slice 007+).
