# Research: Telegram workspace I (Slice 021)

From the code on `main` and the Bot API documentation (10.5, read 2026-12-10).

## What the documentation says
| Question | Answer |
|---|---|
| Update kinds | `chat_join_request` needs `can_invite_users`; `chat_member` needs the bot to be an admin **and** the kind listed in `allowed_updates` |
| Invite links | `creates_join_request` can't be combined with `member_limit`; a bot revokes only its own links |
| After a join request | `user_chat_id` lets the bot write to the person for a short time, even if they never pressed Start |
| Text | 4,096 characters after formatting, 1,024 as a caption; `parse_mode=HTML` knows `b i u s a code pre blockquote tg-spoiler`, no paragraphs or lists |
| Albums | 2–10 items; no buttons; returns one message per photo |
| Files | Photo 10 MB (sides together ≤ 10,000 px), other 50 MB; a `file_id` is reusable without limit |
| Polls | Question 300, 2–12 options of 100, explanation 200; correct answers in `correct_option_ids` |
| Deleting | Own messages for 48 hours; with `can_delete_messages` any time; up to 100 ids a call |
| Editing | No limit for the bot's own messages |
| Topics | No method lists them; service messages announce them |
| Removing people | `banChatMember`; mute (`restrictChatMember`) only in supergroups; until > 366 days or < 30 s = forever |
| Limits | About 30 a second, 1 a second to one chat, 20 a minute to one group |

## R1 · Only staff can bring the bot into a chat
- **Decision:** `my_chat_member` for an unknown chat is accepted when `from` is a connected Telegram account whose user has
  `telegram.run_telegram`; otherwise the bot calls `leaveChat` and no row is written. A known chat follows any change.
- **Rationale:** anyone can add a public bot to any group. Without this, strangers' groups would fill the list and could
  receive a post by mistake.

## R2 · Group messages are dropped before the database
- **Decision:** the bot is an admin, so Telegram sends it every message of its groups. `updates.receive` returns at once
  for a group message without a service field we use (`forum_topic_*`, `migrate_to_chat_id`, `new_chat_title`): no
  `HandledUpdate`, no log. A topic made before the bot came is learnt from `reply_to_message.forum_topic_created`
  (its number and name only); the known numbers are cached so this costs no query either.

## R3 · One approval link per chat, not one per member
- **Decision:** joining is `off`, `approval` (link with `creates_join_request`) or `open` (plain link), with one link on
  the chat. docs/10 §5 planned a personal link per member with a limit of 1.
- **Rationale:** whoever has a personal link gets in, so a forwarded one lets a stranger in. With approval the bot checks
  the person, which is what the owner wants, with no per-member records to make, revoke or leak.

## R4 · The decision on a request
- Connected, active and in the audience → approve. Not connected → decline and answer once to `user_chat_id`
  (`register_first`). Connected but outside → a waiting `JoinRequest` for staff. The audience is
  `{"answers": {question: [choices]}, "verified": bool}` read through `profiles.selectors` (hidden answers count as
  missing). Empty = every connected member.
- **Rationale:** an automatic "no" to a registered member would mostly be a profile not filled in.

## R5 · Posts are written in Wagtail, sent from their own page
- **Decision:** `Post` is a snippet (list, search, filter, form with Draftail, image and document choosers, inline photos
  and buttons). Saving goes to the post's page, a `WorkspacePage` with the preview, the confirmed actions and the results.
  After sending, the form offers only the text and the buttons.
- `markup.py` turns the editor's HTML into Telegram's: paragraphs to line breaks, list items to "• ", `b i s a
  blockquote` kept, the rest dropped, text escaped. The same output feeds the length check, the preview and the sending.
- Photos are sent as a JPEG rendition within 2,560 px, so any library image fits Telegram's limits.
- **Change to docs/10 §5:** it planned uploads deleted after 24 hours. The library already stores, names and shows files.

## R6 · Delivery: one task per post, one row per chat
- **Decision:** `telegram.deliver(post_id)` walks the post's `Delivery` rows. Each is claimed with
  `UPDATE … SET status=sending WHERE status=waiting` (one worker wins), sent, then marked `sent` with the message ids.
  The first chat uploads; the returned `file_id` serves the others.
- Outcomes: refused or blocked → `failed` with a plain reason; 429 → back to `waiting`, the task returns after the wait;
  the connection was never made or 5xx → `waiting`, 3 tries; **no answer after sending** → `unknown`, never repeated by
  itself, because the post may be there.
- A row left in `sending` for 10 minutes (the worker died) becomes `unknown`; a post with `waiting` rows and no task is
  picked up by the minute beat `telegram.due`, which also starts scheduled posts.
- **Rationale:** 10 chats take seconds one after another; parallel tasks would upload the same file ten times.

## R7 · Limits
- `limits.py`: two fixed windows in Redis: 25 a second overall, 18 a minute per group. `telegram.deliver` waits (≤ 1 s)
  or comes back later; a 429 is obeyed as well. Slice 022's broadcasts use the same counters.

## R8 · Plain reasons
- The client keeps Telegram's `description` on the exception as `reason` (not in its text, so it is never logged).
  `reasons.py` maps the known ones ("not enough rights…", "chat not found", "bot was kicked…") to English with what to do;
  others are shown as Telegram wrote them, to staff only.

## R9 · Memberships
- `chat_member` updates of connected members keep `Membership` (in, left, removed, muted until). People who aren't
  connected are ignored. Staff actions go to Telegram first; the row changes when Telegram says so or accepts the call.

## R10 · Adding the bot
- `https://t.me/<bot>?startgroup=add&admin=invite_users+restrict_members+delete_messages+pin_messages+manage_topics` and
  `?startchannel&admin=post_messages+edit_messages+delete_messages+invite_users+restrict_members` open Telegram's own
  picker with the rights chosen.

## R11 · Updates registered
- `allowed_updates` gains `chat_join_request` and `chat_member`; `telegram_setup` already runs on every deploy.
