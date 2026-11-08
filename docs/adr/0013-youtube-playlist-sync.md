# ADR-0013 · A course can follow a YouTube playlist
- **Status:** Accepted · 2026-11-08 (slice 007a).

## Context
Teachers publish on YouTube first. Keeping a course in step by hand (new videos, retitled videos, reordered lists,
videos taken down) is slow and error-prone, and a deleted video leaves a broken lesson. The site has a free YouTube
Data API allowance of 10,000 units a day and no OAuth sign-in to the channel.

## Decision
A playlist can be linked to one series course (new videos land in a chosen chapter) or to one chapter. A Celery
task reads it daily at 03:30 IST and on "Sync now", **read-only**, with a server key (`YOUTUBE_API_KEY`).

| YouTube owns (the sync overwrites) | The website owns (the sync never touches) |
|---|---|
| English lesson title, video title, "About this video" text, poster, duration, order inside a chapter | Chapters, Hindi, publishing, slugs, markers, captions, transcripts, notes, resources |

- New videos become **draft** lessons. The sync never publishes anything new.
- YouTube-owned fields are written to the live page **and** the latest draft. An editor's unpublished draft is never
  published by the sync (live row update + new draft revision when a draft exists).
- A video YouTube reports deleted, private, unembeddable or blocked in India sets `VideoAsset.youtube_available =
  False`, so the existing playable rule hides it everywhere. A video taken out of the playlist hides only that lesson
  (`courses.public.VISIBLE_LESSON`). Both are **hidden, not unpublished**, and come back by themselves.
- YouTube's Hindi title and description may create a lesson's first Hindi **draft** once; after that Hindi is the
  website's.
- Each problem is emailed once. A site ceiling of 2,000 units a day stops runaway syncs; a 200-video playlist costs
  9 units.

## Consequences
+ A course follows the channel with no manual copying; broken videos disappear from the site within a day.
+ About 1 % of the free allowance for 10 playlists of 200 videos; no billing, no OAuth tokens to store.
+ Resolves ADR-0012's open item: a synced video's poster is YouTube's thumbnail and can't be replaced while synced.
− Edits to an English title must be made on YouTube; the admin shows those fields read-only.
− Private playlists can't be synced (a key reads public and unlisted ones; unlisted confirmed live on 2026-11-08).
− Two writes per changed lesson when an editor has a draft open (live row + draft revision).
