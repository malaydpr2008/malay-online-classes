# Contract: what the site reads from YouTube (Data API v3, read-only)

Base `https://www.googleapis.com/youtube/v3/`, `key=$YOUTUBE_API_KEY`, timeout 10 s, 2 retries on 5xx/timeout (backoff 1 s, 4 s). No OAuth, no write calls.

| Method | Query | Fields used | Units |
|---|---|---|---|
| `GET playlists` | `part=snippet,status&id={playlist}` | `items[0].snippet.title`, `status.privacyStatus`; no items → unreadable | 1 |
| `GET playlistItems` | `part=snippet,contentDetails,status&playlistId={p}&maxResults=50&pageToken=` | `contentDetails.videoId`, `snippet.position`, `nextPageToken` | 1 / page |
| `GET videos` | `part=snippet,contentDetails,status,localizations&id={≤50 ids}&maxResults=50` | `snippet.title`, `snippet.description`, `snippet.thumbnails.{maxres,standard,high}.url`, `snippet.liveBroadcastContent`, `contentDetails.duration` (ISO 8601), `contentDetails.regionRestriction`, `status.privacyStatus`, `status.uploadStatus`, `status.embeddable`, `localizations.hi.{title,description}` | 1 / call |

Error mapping (`ytsync.client.YouTubeError.kind`):
| Response | kind | Effect |
|---|---|---|
| 400 `keyInvalid`, 403 `forbidden` on key, 403 `accessNotConfigured` | `key_rejected` | stop all syncing for the run; Admin alert |
| 403 `quotaExceeded` / `dailyLimitExceeded` | `quota` | stop for the day; problem `ceiling_reached` |
| 403 `playlistItemsNotAccessible`, 404 `playlistNotFound`, playlists → 0 items | `unreadable` | this playlist only; problem `playlist_unreadable` |
| 5xx / timeout after retries | `unavailable` | this playlist `error`; retried next run; no alert until 3 runs in a row |

Fixture transport (dev/CI, `YOUTUBE_FIXTURES_DIR`): `{dir}/{method}/{id-or-playlist}[.page{n}].json`, the same bodies as the live API. Variants for tests are chosen with `YOUTUBE_FIXTURES_VARIANT` (e.g. `v2` = titles edited).
