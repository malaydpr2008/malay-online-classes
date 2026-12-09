# Data model: Telegram link (Slice 020)

## `accounts` (changes)
| Model | Field | Notes |
|---|---|---|
| `User` | `verified_phone` `CharField(20, blank)` | The number proven from Telegram |
| | `phone_verified_at` `DateTimeField(null)` | When |
| | `phone_verified` (property) | `bool(phone) and phone == verified_phone` |
| `ConsentRecord` | `Purpose.TELEGRAM_UPDATES` | `telegram_updates` |
| | `action` `CharField(10, default "given")` | `given` · `withdrawn` |
| | `text_version` `CharField(16, blank)` | Of the Telegram consent text |
| | `Source.TELEGRAM`, `Source.WEBSITE` | Where the choice was made |

## `telegram` (new app)
**TelegramAccount**: one per member.
| Field | Notes |
|---|---|
| `user` | `OneToOne(CASCADE, related_name="telegram")` |
| `tg_user_id` | `BigIntegerField(unique)`; also the private chat's id. Never in a response, page or CSV; only in the member's own export |
| `first_name`, `username` | Shown to the member only |
| `linked_at` | |
| `updates_off_at` | null = updates on |
| `blocked_at` | null = not blocked |
| `phone_mismatch_at` | A different number was shared; cleared when a number is verified. Until then the page asks to share again |

`can_message` = `updates_off_at` is null, `blocked_at` is null and `user.is_active`.

**LinkCode**: `user` (`OneToOne`, CASCADE), `code_hash` (unique, 64), `consent_text_version`, `created_at`,
`expires_at`. Deleted when used; daily purge of expired ones.

**HandledUpdate**: `update_id` (`BigIntegerField`, unique), `kind` (`start`, `stop`, `contact`, `disconnect`, `help`,
`blocked`, `unblocked`, `ignored`), `outcome` (`ok`, `expired`, `mismatch`, `not_own_contact`, `taken`, `stranger`,
`error`), `created_at`. No person, no text. Purged after 7 days.

**TelegramSettings** (`BaseGenericSetting`): `open_to_members` (default off). Audit-logged. Permission
`telegram.manage_telegram` (Super Admin, Admin).

## State of a connection
```
not connected ──code + Start──▶ connected, updates on ──/stop · switch──▶ updates off
      ▲                              │      ▲                                  │
      │                         block│      │unblock              /start · switch
      └── disconnect (any state) ── blocked ┘                  ◀───────────────┘
```
Blocking does not change the updates choice. Disconnecting deletes the row and writes a `withdrawn` consent if updates
were on. `verified_phone` is untouched by all of these.

## Settings
`TELEGRAM_BOT_TOKEN` (default empty = the whole feature is off), `TELEGRAM_BOT_USERNAME`
(`MalayOnlineClassesBot`), `TELEGRAM_WEBHOOK_SECRET` (optional, derived), `TELEGRAM_FAKE` (dev/CI),
`TELEGRAM_CONSENT_VERSION` (code constant, `1`).
