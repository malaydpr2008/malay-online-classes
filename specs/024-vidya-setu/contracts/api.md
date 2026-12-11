# Contract: `/api/v1/setu/` (Slice 024)

All need a signed-in member (401/403 as everywhere), answer `private, no-store`, and use the generated client.

| Method and path | Who | Answer |
|---|---|---|
| `GET setu/` | anybody | `{may_apply, telegram, institutes: [{slug, name, city, status, roles, reason}]}`, with own applications in it |
| `POST setu/applications/` (multipart) | may apply | 201 the institute · 400 by field · 404 may not apply · 409 `telegram_missing`, `already_waiting` |
| `GET setu/applications/{slug}/` | applicant, `waiting` or `declined` | the form's values |
| `PUT setu/applications/{slug}/` (multipart, `paper` optional) | the same | 200 · 404 · 409 `already_decided`, `already_waiting` |
| `POST setu/code/` | head of any institute | 204 sent · 404 no head · 409 `telegram_missing` · 429 |
| `POST setu/code/check/` `{code}` | the same | 204 · 400 `{code: "wrong" \| "expired"}` |
| `GET setu/institutes/{slug}/` | its people | `{slug, name, …, status, reason, roles, gate}`; with `gate` ≠ `open` only name, status, reason, roles |
| `PATCH setu/institutes/{slug}/` | head | city, address, phone, teaches |
| `GET setu/institutes/{slug}/people/` | its people | `[{id, name, email (heads only), roles, since, me}]` |
| `PATCH setu/institutes/{slug}/people/{id}/` `{roles}` | head | 200 · 409 `last_head` |
| `DELETE setu/institutes/{slug}/people/{id}/` | head, or oneself | 204 · 409 `last_head` |
| `GET, POST setu/institutes/{slug}/invites/` `{name, roles}` | head | POST 201 with `url`, the only time it is shown |
| `DELETE setu/institutes/{slug}/invites/{id}/` | head | 204 |
| `GET setu/institutes/{slug}/records/` | head | the last 100: `{action, actor, subject, detail, at}` |
| `GET setu/invites/{token}/` | anybody | `{institute, city, roles}` · 404 used, expired or wrong |
| `POST setu/invites/{token}/` | anybody | 200 `{slug}` · 404. Telegram isn't asked here: the gate asks later |

**`gate`** (in this order; an institute that isn't approved has no people yet and answers 404): `telegram` (head without a connection, or the bot is
blocked) · `code` (head without the second step) · `open`.

**Order of refusals** for `setu/institutes/{slug}/…`: not one of its people → **404**, whatever the method · gate closed →
403 `{code: <gate>}` · role missing → 403 `{code: "role"}` · institute paused and not a GET → 409 `{code: "paused"}`.
Leaving (`DELETE` oneself) works while paused.
