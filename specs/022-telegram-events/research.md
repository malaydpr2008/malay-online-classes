# Research: Telegram workspace II (Slice 022)

From the code on `main` (`8e12a15`) and the Bot API documentation (10.5) and bot FAQ, read 2026-12-11.

## What the documentation says
| Question | Answer |
|---|---|
| Buttons that answer | `callback_data` 1–64 bytes; a tap arrives as `callback_query`, which must be in `allowed_updates`; `answerCallbackQuery` shows 0–200 characters |
| Changing the numbers | `editMessageReplyMarkup`; changes count towards the limits of the chat |
| Limits | About 30 messages a second in all, 20 a minute to one group, 1 a second to one person. More costs Telegram Stars (`allow_paid_broadcast`): not used |
| Deleting in a private chat | The bot's own messages, for 48 hours |
| Forwarding | Buttons with `callback_data` aren't forwarded |

## R1 · A message to members is a Post with other receivers
- **Decision:** `Post` gains `to` (`chats`, `members`), `audience` (as a chat's, plus `chats`) and `body_hi`. Writing,
  limits, preview, "Send to me only", scheduling, correcting and deleting are the code of slice 021. "Messages to members"
  is its own menu entry and list over the same table.
- **Rejected:** a `Broadcast` model as docs/10 §6 sketched: a second copy of the content, form, preview and schedule.

## R2 · One row per member, sent in short batches
- **Decision:** starting creates a `MemberDelivery` row for every member who matches and wants messages. The task
  `telegram.message_members` holds a lock per post and claims 40 waiting rows at a time (→ `sending`), checks `can_message` again, sends
  them with 8 threads, writes the results in the main thread, and after 10 seconds queues itself again. A batch lasts about 10 seconds.
- **Rationale:** one call takes 100–200 ms, so one after another 5,000 would take over 8 minutes; with threads only the
  limit counts (20 a second: 250 s). The default worker has 2 places: a task of 5 minutes would hold up emails, a batch of
  10 s doesn't. Threads make HTTP calls only; Django's connections stay in the main thread.
- The first member's message uploads the files; the others reuse `file_id` (as 021 R6).
- Outcomes are 021's: blocked → the account is marked, the row `blocked`; 429 → waits; no answer → `unknown`, never
  repeated by itself; a row left in `sending` for 10 minutes → `unknown`.

## R3 · Room for everything else
- `limits.py`: members take from their own window of 20 a second **and** the common 25, so posts, replies and answers to
  taps always have 5 a second left.

## R4 · An event makes posts
- **Decision:** `Event` holds the facts. Its announcement, reminders and notices are `Post` rows with `event` and `part`
  (`announcement`, `reminder_1d`, `reminder_1h`, `changed`, `cancelled`), whose text is built from the event when sent
  (`event_text.py`), never typed. Unique (event, part, to) for the announcement and the reminders: two workers can't make
  two. Delivery, results, retries and "Needs your attention" are the post's.
- When the time of an event changes after a reminder went out, that reminder becomes `reminder_old`, so the new time
  gets its own. An event can't be changed while it is going out.
- The minute beat `telegram.due` makes reminders: `starts_at − offset ≤ now < starts_at`, announced before that moment,
  not cancelled, and only the latest one that is due.

## R5 · Answers
- **Decision:** `callback_data` is `e:<event>:<g|m|n>`. The update handler stores the answer (one per event and person),
  queues a refresh of the numbers, and returns `answerCallbackQuery` as the webhook's own response. A tap costs 3–4 short queries.
- The person is `person = HMAC(SECRET_KEY, tg_user_id)`, with `user` for connected members. A visitor's id, name and
  username are never stored; the code can't be turned back and is useless elsewhere. On connecting, the rows with the same
  code get the `user`. Visitors' rows go 30 days after the event; the totals are kept on the event.
- The owner chose this over counting registered members only (2026-12-11).

## R6 · The numbers under the buttons
- **Decision:** the first tap takes a lock in the cache and queues `telegram.refresh_numbers` in 5 seconds; taps until
  then change nothing more. The task reads the totals, edits each chat's announcement and the latest reminder if the
  numbers differ from those last shown (`Delivery.shown`), and respects 18 a minute per group (the group's posts share
  that): with many taps a group sees a change every 10 seconds. A tap that comes during the refresh queues the next one, so
  the last state always arrives.

## R7 · Times and words
- Event texts use Django's date formats in the event's language, in India time: "Sat 12 Dec 2026, 5:00 pm" /
  "शनि 12 दिसंबर 2026, शाम 5:00". Fixed words live in `texts.py` in both languages.

## R8 · Who gets a message
- `audience.py`: the rule of `joining.matches` as one query over connected members, through `profiles.selectors`
  (hidden answers count as missing), plus membership of a chat. One test table checks that the query and `matches` agree.
- The page shows three numbers: will get it · messages off · blocked the bot.

## R9 · The staff pages
- The lessons of slice 021 (`validation.md` § Real groups) are requirements here (FR-002). The "Next step" column, the row
  of buttons back to the list, fold-outs drawn as buttons and "Save and go to sending" move into shared helpers; Events,
  Messages and Saved texts use the same ones. E2E walks from the menu and never opens an address directly.
- No new JavaScript: the number of people is on the page after saving, beside the send button; while a message is going
  out the page reloads every 3 seconds, as for posts.

## R10 · Pages that are "not found" for a moment after a deploy
- Seen on 2026-12-10, 18:20 UTC: for some seconds after the new web container started, `/blog` and `/donate` answered 404
  (the copy baked at build time, until `refresh-on-start` ran). A 404 is worse than a wait. Task T003 makes the web server
  hold pages back until that refresh is done, and checks it from outside during the deploy of this slice.
