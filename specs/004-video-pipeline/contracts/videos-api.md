# Contract: Videos API (Slice 004)

All endpoints under `/api/v1/`, documented in OpenAPI (drf-spectacular) and consumed through the generated
client (`just gen-client`). Public endpoints return only published content (003 public rule) and never an
original file path.

## Staff endpoints (session + staff 2FA policy, `videos` permissions)

### `POST /videos/upload-tickets/` — `add_videoasset`
Optional query `?asset={id}` ("Replace with upload", FR-012a; needs `change_videoasset`).
Request `{filename: str, size: int, type: str}` → `201 {ticket: str, endpoint: "/uploads/", chunk_size: int,
max_size: 5368709120, expires_at: datetime}`. `400` when size > max or the extension/type is not
MP4/MOV/MKV/WebM (`code: "too_large" | "unsupported_type"`). `403` without permission or 2FA session.

### `GET /videos/{id}/status/` — `view_videoasset`
`200 {id, status, progress, error, duration_seconds, poster: Image|null, renditions[], duplicate_of: int|null,
updated_at}`. Polled by the admin every 3 s while processing.

### `GET /videos/uploads/{upload_id}/` — `view_videoasset`
The asset created from a finished tus upload (same body as status); `404` until the post-finish hook has run.
Polled by the upload page to open the new asset.

### `POST /videos/{id}/retry/` — `change_videoasset`
Allowed when `failed` (or `ready` for re-process). `202 {status: "processing"}`; `409` otherwise.

### `POST /videos/youtube/` — `add_videoasset`
`{url, title, duration_seconds?}` → `201 {id, status: "ready", youtube_id, poster}`; `400 code: "invalid_youtube_url"`.

## Internal (not routed by Caddy: `/api/v1/internal/*` → 404 at the edge)

### `POST /internal/uploads/hook/` — tusd HTTP hook, `token` secret (existing)
- `pre-create`: verifies `MetaData.ticket`, `Size ≤ ticket.max_bytes`, filename extension; responds
  `{RejectUpload: true, HTTPResponse: {StatusCode: 403|413|415, Body}}` on failure, `{}` otherwise.
- `post-finish`: idempotent on `Upload.ID`; moves the file to `video_originals`, creates `VideoAsset(status=uploaded,
  created_by=ticket.user)`, enqueues `videos.process`. Response `{}`.

## Public endpoints

### Playable (shared shape)
```json
{
  "provider": "self",
  "title": "Quadratic equations — worked examples",
  "duration_seconds": 1834.2,
  "aspect_ratio": 1.7778,
  "has_audio": true,
  "poster": {"src": "/media/images/…jpg", "width": 1280, "height": 720, "alt": "", "sources": [{"type": "image/avif", "srcset": "…"}]},
  "hls_url": "/media/videos/3Zr…/master.m3u8",
  "thumbnails_url": "/media/videos/3Zr…/thumbnails.vtt",
  "youtube_id": null,
  "captions": [{"language": "en", "label": "English", "src": "/media/captions/k9…vtt"}],
  "markers": [{"time": 0, "label": "Introduction"}, {"time": 252, "label": "Worked example"}],
  "transcript": {"language": "hi", "fallback": false, "kind": "timed",
                 "cues": [{"start": 0.0, "end": 4.2, "text": "…"}], "text": null}
}
```
`provider: "youtube"` ⇒ `youtube_id` set, `hls_url`/`thumbnails_url` null. `markers`, `captions`, `transcript`
are empty/null outside lessons. Labels in `captions[].label` are in the requested locale.

### `GET /courses/{slug}/lessons/{lesson}/?locale=` (existing, extended)
`lesson.kind = "video"` ⇒ `lesson.video: Playable` (with markers, captions, transcript). Masterclass lessons
are still served; `course.format = "masterclass"` and `course.path = "/masterclass/{slug}"` tell the web to
redirect permanently.

### `GET /courses/{slug}/?locale=` (existing, extended)
Adds `trailer: Playable | null`; masterclass courses carry `path: "/masterclass/{slug}"` (also in every card).

### `GET /masterclasses/{slug}/?locale=` (new)
`200 {course: CourseDetail, lesson: LessonBody & {video: Playable}, chapters_rail: Marker[]}`; `404` unless the
course is a public masterclass. Cached under tag `cms`.

### `GET /videos/embed/{embed_token}/?locale=` (new)
`200 Playable` (no markers/transcript) for a playable asset referenced by published content (block, trailer,
lesson); `404` otherwise. Used by `/[locale]/embed/video/[token]`. Token = the asset's `embed_token`
(`secrets.token_urlsafe(12)`, stable across re-processing; added to VideoAsset).

### Block 14 representation (`VideoBlock`)
`{component: "VideoBlock", provider: "youtube"|"library", title, caption, video_id?, embed_url?,
poster?: Image, duration_seconds?}` — `video_id` unchanged for YouTube blocks (R14).

## Errors and caching
Errors use the existing DRF shape `{detail, code}`. Public reads carry the `cms` cache tag; asset changes
(ready, provider switch, poster) call the 002 revalidation so pages refresh within 10 s.
