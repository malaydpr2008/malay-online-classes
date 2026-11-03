# Data Model: Video Pipeline & Player (Slice 004)

New app `videos` (research R1) plus additions to `courses` and the `VideoBlock`. `T` = translatable
(wagtail-localize), `S` = synchronised across translations (003 R3). Timestamps (`created_at`, `updated_at`)
on every model.

## VideoAsset (snippet, `videos`)
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | internal; never in public URLs |
| embed_token | Char 16 unique | `secrets.token_urlsafe(12)`; public id for `/embed/video/{token}`, stable across re-processing |
| title | Char 200 | internal library title |
| provider | choice `self` · `youtube` · `bunny` | `bunny` reserved, not offered in forms (FR-002) |
| youtube_id | Char 11, blank | validated by `videos.youtube.youtube_id()`; required for provider `youtube` |
| status | choice `uploaded` · `processing` · `ready` · `failed` | self-hosted pipeline state; YouTube-only assets are `ready` |
| progress | small int 0–100 | while processing |
| error | Text, blank | readable failure reason |
| attempts | small int | processing attempts (max 3, R4) |
| heartbeat_at | datetime null | last progress write (stale recovery) |
| duration_seconds | float null | from ffprobe or the YouTube form (R13); required for provider `youtube` (markers are checked against it) |
| width, height | int null | display size after rotation |
| has_audio | bool | disables volume controls when false |
| poster | FK `wagtailimages.Image` null, SET_NULL | automatic (collection "Video posters") or custom |
| poster_is_custom | bool | processing never overwrites a custom poster |
| stream_path | Char 64, blank | `videos/{stream_token}` of the live HLS output (R4-5, R5) |
| renditions | JSON `[{height, bitrate}]` | available qualities |
| thumbnails_path | Char 120, blank | `videos/{stream_token}/thumbnails.vtt` |
| original_path | Char 300, blank | path inside the private `video_originals` volume (R3) |
| original_name | Char 255 | the uploaded file name |
| size_bytes | bigint null | |
| checksum_sha256 | Char 64, blank, indexed | duplicate warning |
| tus_upload_id | Char 64, blank, unique when set | idempotent post-finish hook |
| created_by | FK User null, SET_NULL | |
| ready_at | datetime null | |

Indexes: (`status`), (`provider`), (`checksum_sha256`). Constraints: `provider='youtube' ⇒ youtube_id <> ''` and `youtube_id <> '' ⇒ duration_seconds IS NOT NULL`;
`progress BETWEEN 0 AND 100`.

**Derived (properties, not columns):** `available_providers` (`self` when `stream_path` and status ready;
`youtube` when `youtube_id`), `is_playable` (provider in available_providers), `aspect_ratio`.

**State machine (self pipeline):**
```
uploaded ──process──▶ processing ──ok──▶ ready
                          │  └─fail/attempts=3─▶ failed ──retry──▶ processing
                          └─stale heartbeat & attempts<3──▶ processing (re-queued)
ready ──reprocess──▶ processing (old stream_path stays live until the new one is ready)
```
Delete: only when ReferenceIndex shows no usage (lessons, trailers, blocks); removes original, stream dir,
automatic poster.

## Upload ticket (no table)
`django.core.signing` payload `{user_id, max_bytes, iat}`, salt `videos.upload`, max age 24 h. Sent in tus
metadata `ticket`; checked by the pre-create hook (R2).

## courses additions

### LessonPage (existing page)
| Field | Type | Notes |
|---|---|---|
| kind | + `video` becomes authorable | `AUTHORABLE_KINDS` gains `VIDEO` |
| video | FK VideoAsset null, PROTECT | S; required when kind = video |
| markers | StreamField [`MarkerBlock(time: int seconds, label: Char 120)`] | label T, time S (R10); sorted, unique times, ≤ duration |
| duration_minutes | existing | for video lessons = ceil(asset duration / 60), recomputed on save and when the asset's duration changes |

Orderables (S, parental key `lesson`):
| Model | Fields | Notes |
|---|---|---|
| `LessonCaption` | language (`en`·`hi`), file (FileField `captions/{token}.vtt`), sort order | unique (lesson, language); validated WebVTT ≤ 2 MB (R11) |
| `LessonTranscript` | language, file (`.vtt`/`.txt`), kind (`timed`·`plain`), cues JSON `[{start,end,text}]`, text | unique (lesson, language); parsed on save |

### CoursePage (existing page)
| Field | Type | Notes |
|---|---|---|
| trailer | FK VideoAsset null, PROTECT | S, optional (FR-025) |

### Rules changed in `courses`
- Masterclass course: exactly one chapter and one lesson, kind video (R9); public by the standard rule
  (course + chapter + lesson live, lesson's asset playable).
- Public path of a masterclass course = `/masterclass/{slug}`; its lesson path redirects there.
- A video lesson cannot be published unless `video.is_playable` (R12).

## VideoBlock (#14, `cms/blocks/video.py`)
| Field | Type | Notes |
|---|---|---|
| provider | choice `library` · `youtube` (default `youtube`) | existing field, new choice (R14) |
| video | SnippetChooserBlock(VideoAsset), optional | required when provider = library |
| url | YouTubeURLBlock, optional | required when provider = youtube (existing) |
| title, caption, poster | existing | poster overrides the asset poster |

## Playable (API value object, not stored)
`{provider, title, duration_seconds, aspect_ratio, poster{src,srcset,width,height,alt}, hls_url?, thumbnails_url?,
youtube_id?, has_audio, captions[{language,label,src}], markers[{time,label}],
transcript{language, fallback, kind, cues[]|text}?}` — built at read time from the asset and the using
content (R12). See [contracts/videos-api.md](contracts/videos-api.md).
