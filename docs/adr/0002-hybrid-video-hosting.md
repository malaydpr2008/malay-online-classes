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

## Correction · 2026-11-08
Cloudflare's [terms](https://developers.cloudflare.com/fundamentals/reference/policies-compliances/delivering-videos-with-cloudflare/)
don't allow `self` video through its free CDN, and they apply to Tunnel public hostnames too. So **`self` video must not be
public through the tunnel.** Public videos use `youtube` until the server has a public IP and a DNS-only subdomain, or a paid
video service. YouTube videos play in YouTube's own player ([ADR-0012](0012-youtube-own-player.md)).
