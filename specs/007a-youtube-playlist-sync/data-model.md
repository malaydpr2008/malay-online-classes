# Data Model: YouTube Playlist Sync (Slice 007a)

New app `ytsync`. All times are UTC in the DB and shown in Asia/Kolkata. Links point to **English source** pages; Hindi pages follow by `translation_key`.

## PlaylistLink (new)
| Field | Type | Rules |
|---|---|---|
| playlist_id | char(64), unique | from `list=` of the pasted link; `^[A-Za-z0-9_-]{10,64}$` |
| title | char(200) | YouTube playlist title, refreshed each sync |
| course | FK CoursePage, null, CASCADE | set for a course link |
| chapter | FK ChapterPage, null, CASCADE | set for a chapter link |
| landing_chapter | FK ChapterPage, null, SET_NULL | course links only; null → first chapter, then "New videos" draft chapter |
| linked_by | FK User, null, SET_NULL | alert recipient (R13) |
| created_at / last_synced_at / last_manual_at | datetime | `last_manual_at` drives the 60 s limit |
| last_outcome | char: `ok` · `error` · `skipped` · `never` | |
| last_summary | JSON | `{new, updated, unavailable, left, moved}` |
| last_error | text | plain message for the admin |

Constraints: exactly one of `course`/`chapter` (CheckConstraint). The course (or the chapter's course) has format `series`. A course has either one course link or chapter links, never both (validated in `ytsync.services.link`). Pages are English source pages.

## SyncedItem (new)
| Field | Type | Rules |
|---|---|---|
| link | FK PlaylistLink, CASCADE | |
| youtube_id | char(11) | unique with `link` |
| position | int | playlist position (0-based) |
| video | FK VideoAsset, PROTECT | |
| lesson | FK LessonPage, null, SET_NULL | English lesson |
| lesson_key | UUID, null | the lesson's `translation_key` (used by the public rule, R5) |
| state | char: `present` · `left` · `kept` · `deleted_on_site` | |
| snapshot | JSON | last applied YouTube fields (R9) |
| hi_prefilled | bool | set once (R11) |
| last_seen_at | datetime | |

State transitions:
```
(new) → present
present → left              video missing from playlist this sync      (hidden, alert)
left → present              video back in playlist                     (shown, problem cleared)
left → kept                 Editor "Keep on the website"               (detached; public if published)
present|left → deleted_on_site   Editor deleted the lesson (page delete signal)
deleted_on_site → present   Editor "Bring back" (a new draft lesson is created at the next sync)
kept → (terminal)           sync never touches it again
```
Only `present` items are written by the sync. Unlinking a playlist deletes its items (CASCADE), and their lessons stay as ordinary lessons. A lesson is "synced" while it has a `present` or `left` item.

## SyncRun (new)
| Field | Type |
|---|---|
| link | FK PlaylistLink, null (null = the run-wide key or ceiling check) |
| trigger | `daily` · `manual` · `link` |
| triggered_by | FK User, null |
| started_at / finished_at | datetime |
| units | int (YouTube units used) |
| summary | JSON (as `last_summary`) |
| outcome | `ok` · `error` · `skipped` |
| error | text |

Daily units = `Sum(units)` over runs started since midnight America/Los_Angeles (R3). Runs are kept for 90 days (pruned by the daily task).

## SyncProblem (new)
| Field | Type |
|---|---|
| link | FK PlaylistLink, null (null for key or ceiling problems) |
| item | FK SyncedItem, null |
| kind | `unavailable` · `left_playlist` · `playlist_unreadable` · `key_rejected` · `ceiling_reached` · `hindi_unreadable` |
| opened_at / alerted_at / cleared_at | datetime, null |

At most one open problem per `(link, item, kind)` (a partial unique constraint `cleared_at IS NULL`). `hindi_unreadable` is never emailed.

## VideoAsset (changed)
- `youtube_available` bool, default True. False removes `youtube` from `available_providers`, so `is_playable` is False for YouTube-provider assets (R4). Added to `videos.signals.WATCHED`, so totals and revalidation follow.
- `poster` is read-only in the admin while the asset has a `present` SyncedItem.

## LessonPage (changed)
- `about_video` TextField(blank=True, default=""), translatable. Read-only in the admin while synced. Exposed in the lesson API.
- `courses.public.VISIBLE_LESSON` also excludes `translation_key` in the `lesson_key`s of `left` items (R5).
