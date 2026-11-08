# Contract: site changes (public API, admin, permissions)

## Public API (OpenAPI, regenerated with `just gen-client`)
- `GET /api/v1/courses/{course}/lessons/{lesson}/` gains `about_video: string` (plain text, `""` when empty; Hindi when the Hindi page has it, otherwise the English fallback with the existing `fallback` flag). No other public endpoint changes.
- Course, catalog, path and progress endpoints change only through the public rule: lessons of `left` items and of unavailable YouTube videos are not public (counts and totals follow).

## Admin (Wagtail admin, staff 2FA policy; not part of OpenAPI)
| Route | Method | Who (permission) | Does |
|---|---|---|---|
| `/cms-admin/youtube-sync/` | GET | `ytsync.view_playlistlink` | List links, units today / ceiling, key status |
| `/cms-admin/youtube-sync/link/` | GET, POST | `ytsync.add_playlistlink` | Link form; checks readability (1 unit); starts the first sync |
| `/cms-admin/youtube-sync/{id}/` | GET | view | Items with state, problems, last 20 runs |
| `/cms-admin/youtube-sync/{id}/sync/` | POST | `ytsync.change_playlistlink` | Sync now (60 s limit; 429-style message) |
| `/cms-admin/youtube-sync/{id}/unlink/` | GET confirm, POST | `ytsync.delete_playlistlink` | Unlink; lessons stay |
| `/cms-admin/youtube-sync/items/{id}/keep/` | POST | change | `left → kept` |
| `/cms-admin/youtube-sync/items/{id}/bring-back/` | POST | change | `deleted_on_site → present` |

## Permissions
| Role | View | Link | Sync now | Unlink | Keep / Bring back |
|---|---|---|---|---|---|
| Content Editor | ✅ | ✅ | ✅ | ✅ | ✅ |
| Reviewer | ✅ | ✅ | ✅ | ✅ | ✅ |
| Admin / Super Admin | ✅ | ✅ | ✅ | ✅ | ✅ |
| Instructor, Learner, Visitor | ❌ | ❌ | ❌ | ❌ | ❌ |
Publishing synced lessons follows the existing page permissions and the review workflow. The key itself is never shown, only "key set / missing / rejected".

## Management commands and recipes
- `manage.py ytsync [--link ID] [--fixtures-variant v2]` → `just yt-sync`
- `manage.py ytsync_check <playlist-url>` → `just yt-check URL` (live check C1/C3: prints readability, item count, privacy statuses, whether `localizations` came back, and units used)
- `manage.py seed_ytsync` → `just seed-ytsync` (after `seed-courses`; fixture transport; course `physics-on-youtube` with one chapter link, 3 videos, one with Hindi localizations)
