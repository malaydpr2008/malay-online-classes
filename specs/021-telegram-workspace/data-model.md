# Data model: Telegram workspace I (Slice 021)

All in app `telegram`. Permission `telegram.run_telegram` (Super Admin, Admin).

**Chat**: `tg_chat_id` (BigInteger, unique) · `kind` (`group`, `supergroup`, `channel`) · `title` · `username` · `is_forum` ·
`rights` (list of the `can_*` names held; empty when not an admin) · `member_count` · `audience` (JSON, research R4) ·
`join_mode` (`off`, `approval`, `open`) · `invite_link` · `added_by` (SET_NULL) · `removed_at` · `checked_at` ·
`created_at`. Usable = `removed_at` is null.

**Topic**: `chat` · `thread_id` · `name` · `closed`. Unique (chat, thread_id).

**Membership**: `chat` · `user` (CASCADE) · `state` (`in`, `left`, `removed`) · `muted_until` · `joined_at` · `changed_at`.
Unique (chat, user). Deleted when the member disconnects.

**JoinRequest**: `chat` · `user` (CASCADE) · `state` (`waiting`, `approved`, `declined`, `gone`) · `decided_by` (null = the
bot) · `created_at` · `decided_at`. One waiting row per chat and user. Decided rows are purged after 90 days. Strangers
never get a row.

**Post** (clusterable): `author` (SET_NULL) · `kind` (`text`, `photos`, `document`, `poll`, `quiz`) · `body` (rich text) ·
`document` (SET_NULL) · `question`, `options` (one a line), `multiple`, `correct`, `explanation` · `silent` · `pin` ·
`targets` (`["<chat id>", "<chat id>:<topic id>"]`) · `send_at` · `status` · `created_at` · `sent_at` ·
`failures_seen_at` · `sent_files` (Telegram's `file_id`s, reused for the next chats). **PostPhoto** (ordered; `image` SET_NULL), **PostButton** (ordered; `label`, `url`).

```
draft ⇄ scheduled ──▶ sending ──▶ sent · partly_failed · failed ──▶ deleted
  └──────────────────────▲            └── try the failed ones again ──▶ sending
```

**Delivery**: `post` · `chat` · `topic` (null) · `status` (`waiting`, `sending`, `sent`, `failed`, `unknown`, `deleted`) ·
`message_ids` · `file_ids`? no: kept on the post as `sent_files` (JSON) · `error` (plain reason) · `note` (why an edit, pin
or delete failed) · `pinned` · `tries` · `not_before` · `claimed_at` · `sent_at`. Unique (post, chat, topic), null topics
equal.

**HandledUpdate** gains kinds `chat`, `join_request`, `member`, `topic` and outcomes `approved`, `declined`, `waiting`,
`left_chat`.

**Export** (`format_version` 7): `telegram.groups` (title, state, joined_at) and `telegram.join_requests` (title, state,
created_at).

Audit log: Chat (audience, join_mode, removed_at), JoinRequest (state, decided_by), Membership (state, muted_until), Post
(status, send_at). Their names in the log are numbers, never titles of people or texts.
