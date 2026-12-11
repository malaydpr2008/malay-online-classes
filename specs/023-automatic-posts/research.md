# Research: Automatic Telegram posts (Slice 023)

From the code on `main` (`905f0f1`), 2026-12-11.

## R1 · Looking once a minute, not listening to "published"
- **Decision:** task `telegram.notice_new` (beat, 60 s) asks for public pages first published since the rule began (at most
  7 days back) that have no `Noticed` row.
- **Rationale:** "public" isn't one event: a course becomes public with its first lesson, an article with its blog, an Answer
  with its video; pages are published by people, the schedule, workflows and the YouTube sync. The public rules of `courses`,
  `qa` and `blog` already say what visitors see. Publishing does no extra work, and nothing is lost while the worker is down.
- **Rejected:** `page_published` signals: each case above would need its own.

## R2 · New, once ever
- Unique (kind, key) in `Noticed`, where the key is the page's `translation_key`: the second language isn't a second page. The
  rule's row is locked while looking, so two workers take turns.
- A page is old when any of its versions was first published before the rule began.
- The row stays when the post is deleted.

## R3 · A post made of a page
- **Decision:** `Post.source` and `source_key`; `body`, `body_hi` and one button with both addresses are filled in from the
  page and filled in again each minute while the post is open and `follows` is true. Staff changing a text ends that.
- **Rationale:** staff see and can change an ordinary post; a correction or a translation some minutes later still gets in.

## R4 · The picture
- **Decision:** the share card (slice 008) in the chat's language, as a photo with the text as its caption (1,024 characters).
  It is drawn when the post goes out and uploaded for each chat (about 100 KB).
- **Rejected:** Telegram's own link preview (repeats the title and text, may be cached from before a correction); the cover
  (an Answer has none).

## R5 · One post, two languages
- `Chat.language` (default English). A delivery gets `body_hi`, the Hindi card and the Hindi address when its chat is Hindi and
  the post has a Hindi text; else the page's first language (English if it has it).

## R6 · Lessons
- New lessons are grouped by course. An open post of that course that still follows takes them in; otherwise one is made,
  unless the last one is from today: then they wait for tomorrow. Lessons of a course that became public today are noticed
  without a post.

## R7 · When the page is gone
- Sending asks the public rules again. No public version → the post isn't sent: "The page isn't on the website any more".
