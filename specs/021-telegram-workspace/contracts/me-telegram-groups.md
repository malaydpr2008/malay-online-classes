# Contract: `GET /api/v1/me/telegram/groups/`

Signed in; 404 when Telegram isn't shown to this account (as `me/telegram/`). `private, no-store`.

```json
[{ "title": "Class 10", "kind": "group", "topics": false, "joining": "approval", "state": "none", "url": "https://t.me/+…" }]
```
- `kind`: `group` · `channel`. `joining`: `approval` · `open`. `state`: `none` · `waiting` · `in`.
- Only chats in use, with joining on and a link, whose audience the member matches, by title. Not connected → `[]`.
- A member who was removed from a chat doesn't see it. No Telegram ids, counts or other members, ever.

Web: `lib/me.ts` `telegramGroups()`; `components/account/TelegramGroups.tsx` on `/me/telegram` below the connection, after it
is connected; nothing when the list is empty. Strings `me.telegram.groups.*` en/hi.
