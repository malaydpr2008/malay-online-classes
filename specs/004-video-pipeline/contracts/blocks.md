# Contract: Blocks (Slice 004)

## #14 Video embed (`cms/blocks/video.py` → `apps/web/src/blocks/VideoBlock.tsx`)
Allowed: page streams and the lesson subset (unchanged).

| Field | Type | Rules |
|---|---|---|
| provider | `library` · `youtube` (default `youtube`) | |
| video | VideoAsset chooser | required when `library`; must be playable at publish time |
| url | YouTube URL | required when `youtube` (existing validation) |
| title | text ≤ 120 (T) | play button name and frame title |
| caption | text ≤ 200 (T), optional | `<figcaption>` |
| poster | image (optional) | overrides the asset / YouTube thumbnail |
| shared options | theme, spacing, width, anchor_id, visible_on | as every block |

API JSON: see `contracts/videos-api.md` § Block 14.

**Rendering (server component, no client code — 002 R16):**
- `youtube`: unchanged (link to YouTube + `data-enhance="video"` → nocookie iframe on click).
- `library`: `<figure>` with `VideoPoster` inside `<a href="/{locale}/embed/video/{token}" data-enhance="video"
  data-video-src="/{locale}/embed/video/{token}?autoplay=1" data-video-title="{title}">`; the existing enhance
  handler swaps in an iframe (aspect ratio from the asset, `allow="autoplay; fullscreen; picture-in-picture"`).
  The embed page starts playback on load when `autoplay=1` (user gesture already happened in the parent).
- Duration badge (`formatClock`) on the poster.

**Gallery:** `/dev/blocks` fixtures for library (seeded asset) and YouTube, every theme.

**Tests:** pytest JSON shape for both providers + `clean()` rules + legacy block JSON unchanged; Vitest render
(both providers, a11y name, duration badge); e2e: click → iframe → plays (Chromium), axe on gallery.

## Not in this slice
Hero `video-bg` variant stays deferred (home LCP/JS budgets; spec Assumptions).
