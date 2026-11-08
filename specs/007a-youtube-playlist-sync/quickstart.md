# Quickstart: YouTube Playlist Sync (Slice 007a)

Prerequisites: `just dev-up`, `just migrate`, `just seed-cms`, `just seed-courses`, then `just seed-ytsync` (dev and CI only; uses the fixture transport, so no key is needed). It makes the series course `physics-on-youtube` with one chapter linked to fixture playlist `PLmocDemo01`, 3 synced lessons (one published, one with Hindi localizations on YouTube) and their library videos.

## Demo (acceptance criteria)

1. **New video arrives as a draft.** `just yt-sync --fixtures-variant v2` (the playlist gains a 4th video). `/cms-admin/` → YouTube sync → the link shows "1 new". The new lesson is a draft in playlist position; `/courses/physics-on-youtube` still shows only the 1 published lesson. (SC-002)
2. **A title edited on YouTube updates the site.** The same `v2` variant changes video 1's title and description. After the sync, `/courses/physics-on-youtube/{lesson-1}` shows the new title and "About this video" text within 10 s; `/hi/...` keeps its Hindi title; page history shows "YouTube sync". (SC-001)
3. **Daily sync inside the quota.** `just yt-sync` prints units per playlist; the admin shows units today. For volume: `pytest ytsync/tests/test_quota.py -k volume` syncs 10 × 200 recorded videos and asserts ≤ 100 units, then records the number. (SC-003)

## Other checks

4. **Unavailable.** Variant `v3` makes video 2 private: the lesson leaves the public course, totals drop, `just mail` shows one email; run `v3` again → no second email; back to `v2` → it returns.
5. **Left the playlist.** Variant `v4` drops video 3: hidden and alerted; "Keep on the website" makes it public again.
6. **Hindi prefill.** After the first sync, the lesson whose video has Hindi localizations has a Hindi draft with YouTube's Hindi title (translation editor); edit it, change the Hindi on YouTube (variant `v5`), sync → the site's Hindi is unchanged.
7. **Errors.** Unset the fixtures and key: the YouTube sync page says "No YouTube key set" and linking is off; with a bad key (`YOUTUBE_API_KEY=bad`, live) the run records `key_rejected` and emails Admins once.
8. **Live check (owed before merge).** With a real `YOUTUBE_API_KEY` in `.env`: `just yt-check <unlisted playlist URL>` and record readability, privacy statuses, `localizations` and units in `research.md` C1–C3.

## Gates

`just verify`, `just e2e-ci` (new `e2e/ytsync-lesson.spec.ts`), `just lcp-compare` (lesson page with "About this video"). Units per sync and the 200-video sync time go in `validation.md`.
