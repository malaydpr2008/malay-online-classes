# Data model: Automatic Telegram posts (Slice 023)

All in app `telegram`, migration `0006`. Permission: `telegram.run_telegram` (exists).

**AutoRule** (audited: mode, targets): `kind` (`course`, `article`, `question`, `lessons`; unique) · `mode` (`off`, `draft`,
`send`; default `draft`) · `targets` (as a post's; null = every chat) · `since` (when it was made, or turned on again).
The four rows are made on first use.

**Noticed**: `kind` (`course`, `article`, `question`, `lesson`) · `key` (`translation_key`) · `post` (null; SET_NULL) ·
`created_at`. Unique (kind, key). Never deleted.

**Post** gains: `source` (`""` or a rule's kind) · `source_key` (the page; for lessons the course) · `follows` (the texts
follow the page until staff change them). Its kind is `photos`, without `photos` rows: the picture is the share card.

**PostButton** gains: `label_hi`, `url_hi`. **Chat** gains: `language` (`en`, `hi`; default `en`; audited).

```
noticed ──▶ draft ──▶ (staff) ──▶ sending …            mode "draft"
       └──▶ scheduled (+10 min; lessons 19:00 IST) ──▶ sending …   mode "send"
```

Beat: `telegram.notice_new`, every minute.
