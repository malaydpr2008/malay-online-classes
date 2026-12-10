# Data model: Telegram workspace II (Slice 022)

All in app `telegram`, migration `0005`. Permission: `telegram.run_telegram` (exists).

**Event** (audited: status, starts_at): `author` (SET_NULL) · `title` (≤ 120) · `body` (rich text, as a post's) ·
`image` (SET_NULL) · `starts_at` · `ends_at` (null) · `place` (≤ 200) · `link` (URL) · `language` (`en`, `hi`) ·
`targets` (as a post's) · `remind_1d`, `remind_1h` (true) · `tell_people` (true: those who said Going or Maybe get the last
reminder themselves) · `status` · `going`, `maybe`, `not_going` (totals, recounted from the answers) · `announced_at` ·
`announce_at` (when it is scheduled for) · `cancelled_at` · `created_at`.

```
draft ⇄ scheduled ──▶ announced ──▶ cancelled
                          └─ "over" is shown once starts_at (or ends_at) has passed; not stored
```

**EventAnswer**: `event` (CASCADE) · `person` (64 hex: HMAC of the Telegram id) · `user` (null; CASCADE) · `answer`
(`going`, `maybe`, `not_going`) · `changed_at`. Unique (event, person). Rows without `user` are deleted 30 days after the
event; those of members 90 days after it. The totals stay on the event.

**Post** gains: `to` (`chats`, `members`; default `chats`) · `audience` (JSON: `{"answers", "verified", "chats"}`) ·
`body_hi` (rich text) · `event` (null; CASCADE) · `part` (`""`, `announcement`, `reminder_1d`, `reminder_1h`,
`reminder_old` (a reminder of a time that has since changed), `changed`, `cancelled`) · `counts` (JSON: `sent`, `blocked`, `off`, `failed`, `unknown`, `stopped`; written at the end). Status gains
`stopped`. Unique (event, part, to) where part is the announcement or a reminder. The Posts list shows `to=chats` without
an event; Messages shows `to=members` without an event.

**Delivery** gains: `shown` (JSON: the numbers last put under the buttons).

**MemberDelivery**: `post` (CASCADE) · `user` (CASCADE) · `status` (`waiting`, `sending`, `sent`, `blocked`, `off`,
`failed`, `unknown`, `stopped`, `deleted`) · `message_ids` · `error` · `note` · `tries` · `not_before` · `claimed_at` · `sent_at`.
Unique (post, user). Index (post, status). Deleted 90 days after sending, and when the member disconnects.

**SavedText** (audited: name): `name` (≤ 80, unique) · `body` · `body_hi` · `created_at` · `changed_at`.

**HandledUpdate** gains kind `answer` and outcomes `too_late`, `unknown_event`.

**Export** (`format_version` 8): `telegram.events` (title, starts_at, answer, changed_at), `telegram.messages` (sent_at,
status).

Beats: `telegram.due` (exists) also makes reminders and picks up stopped batches; `telegram.purge` (exists) also deletes
old answers and member deliveries.
