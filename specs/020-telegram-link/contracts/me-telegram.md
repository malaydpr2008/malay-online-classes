# Contract: member API (`/api/v1/me/`)

Signed-in members only. `telegram_available: false` → every `me/telegram/` call answers 404, except for someone already
connected.

**`GET me/`** gains `phone_verified: bool`, `telegram_available: bool`.

**`GET me/telegram/`** → 200
```json
{ "connected": true, "name": "Priya", "username": "priya_s", "updates": true, "blocked": false,
  "phone": "verified", "linked_at": "2026-12-10T10:00:00Z" }
```
`phone`: `verified` · `not_shared` · `mismatch`. Not connected: `connected: false`, the rest null. `no-store`.

**`POST me/telegram/code/`** `{ "consent": true }` → 201 `{ "url": "https://t.me/…?start=…", "expires_at": "…" }`.
`consent` missing or false → 400. Already connected → 409. Throttle `telegram_code` 20/hour.

**`PATCH me/telegram/`** `{ "updates": false }` → 200, the new state. Not connected → 409.

**`DELETE me/telegram/`** → 204; repeating it is fine.

**`GET me/consents/`** rows gain `action`, `text_version`.

**Export** `format_version` 6: `profile.phone_verified_at`, and `telegram`: `tg_user_id`, `first_name`, `username`,
`linked_at`, `updates_off_at`, `blocked_at`, or null.
