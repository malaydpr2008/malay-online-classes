# ADR-0002 · Hybrid video hosting
- **Status:** Accepted · 2026-11-02

## Context
A home internet upload link supports only a few simultaneous HD viewers (each needs about
3–5 Mbps). Cloudflare's free CDN terms discourage serving large volumes of video. Courses are
free, and some videos may go viral through WhatsApp.

## Decision
Each `VideoAsset` has a `provider`: `self` (ffmpeg HLS, served by Caddy), `youtube` (unlisted
embed) or `bunny` (Bunny Stream, added later). The admin chooses per video and can switch
without touching lessons. The player component abstracts providers.

## Consequences
+ Zero cost while traffic is low. Hot videos can move to a CDN with one change.
+ Chapter markers, transcripts and progress work the same for every provider (YouTube via the IFrame API).
− Two code paths for playback and progress events. Covered by provider contract tests.
