# Research: Telegram link (Slice 020)

Decisions from the code on `main` and Telegram's official documentation (Bot API **10.5**, features, FAQ; read
2026-12-10).

## Spike: what the documentation says

| Question (docs/10, *check*) | Answer |
|---|---|
| Messages a second, overall | About 30; above that 429 with `parameters.retry_after`. Paid broadcasts (up to 1,000/s) need 100,000 Stars and 100,000 monthly users: not for us |
| One chat | About 1 a second |
| One group | 20 a minute |
| Files | Send up to 50 MB, download up to 20 MB |
| Start link | `https://t.me/<bot>?start=<param>`, `A-Za-z0-9_-`, at most 64 characters |
| Webhook | HTTPS on 443/80/88/8443; `secret_token` (1–256 of `A-Za-z0-9_-`) comes back in `X-Telegram-Bot-Api-Secret-Token`; a non-2xx answer is repeated; `getWebhookInfo` gives the pending count and last error |
| Duplicates | `update_id` identifies an update; after a week without updates the next id is random |
| Own contact | `Contact.user_id` is the owner of the card; it may be missing or someone else's |
| Ids | Up to 52 significant bits: `BigIntegerField` |

Not documented, so handled both ways: `Contact.phone_number` with or without the leading `+`.

## R1 · A thin client on `requests`, no bot framework
- **Decision:** `telegram/client.py`: `BotApi.call(method, **params)` over `requests` (already a dependency, the
  `ytsync/client.py` pattern), 10 s timeout, errors mapped to `Blocked` (403), `RetryAfter` (429), `Refused` (other
  4xx), `Outage`. `TELEGRAM_FAKE` picks `FakeTransport`.
- **Rationale:** five methods are needed. `python-telegram-bot` and `aiogram` are async frameworks with their own loop
  (constitution VIII).
- **The token is part of the URL.** `requests` puts the URL in its exceptions, so every error is re-raised `from None`
  with the method and error type only, and `urllib3` logs at WARNING. A test fails if the token is in any log record
  or exception text.

## R2 · Updates are handled in the request; answers go through Celery
- **Decision:** the webhook checks the secret (`constant_time_compare`), then in one transaction inserts the
  `update_id` (a duplicate answers 200 and does nothing), runs the handler (database work only), and queues the answer
  with `transaction.on_commit` as `telegram.send`. A handler bug is logged, kept as outcome `error` and answered 200, so
  one bad update can't block those behind it. A database failure answers 500 and Telegram repeats it.
- **Rationale:** handling takes milliseconds and the page must change within 5 s. It also means the raw update is never
  stored or queued.
- **Change to docs/10 §6:** it planned raw updates kept 7 days. They hold phone numbers and private messages, so we keep
  only the id, kind and outcome (FR-018).

## R3 · Connect codes
- **Decision:** `secrets.token_urlsafe(32)` (43 characters), stored as SHA-256, 15 minutes, one per member (a new one
  replaces the old), used once under `select_for_update`. Issued only by `POST` with `consent: true`.

## R4 · The bot names the account first
- **Decision:** Start connects at once; the first answer says "This Telegram is now connected to **Priya S.**
  (p•••@gmail.com)" with two keyboard buttons: Share my phone number (`request_contact`) and This is not my account.
- **Rationale:** someone could send a victim their own link. If the victim then shared their phone, it would be saved to
  the attacker's profile. The partly hidden **email** is always shown because the name is free text an attacker could
  set to anything. A separate "yes, it's me" tap would slow everyone down without saying more.

## R5 · Verification belongs to the number, not the account
- **Decision:** `User.verified_phone` and `User.phone_verified_at`; `phone_verified` is true when `phone` is not empty
  and equals `verified_phone`.
- **Rationale:** the phone changes from `/me`, `/me/welcome` and the Django admin, some with `update_fields`. Comparing
  needs no clearing hook anywhere and can't be forgotten (FR-011). Filters use `phone=F("verified_phone")`.
- **Comparison:** the shared number gets a `+` if missing, then must equal the stored E.164 phone. With no phone on the
  profile it goes through `e164_validator` and is saved.
- A different number is compared in memory and dropped; only the time of the mismatch is kept.

## R6 · Consent: given and withdrawn are both rows
- **Decision:** `ConsentRecord` stays append-only and gains purpose `telegram_updates`, `action` (`given` default,
  `withdrawn`), `text_version` and sources `telegram` and `website`. The current state is
  `TelegramAccount.updates_off_at`. `/me/privacy` lists both kinds.
- **Rationale:** existing rows need no change. The history proves what was agreed and when (DPDP).

## R7 · One door for messages we start
- **Decision:** `telegram.messages.to_member(user, key, **params)` checks connected, updates on, not blocked, account
  active, again inside the task just before sending. Slices 021–022 use it. Direct answers use `reply(chat_id, …)`,
  called only by the webhook handlers; a guard test checks nothing else calls it.
- Texts live in `telegram/texts.py` (en/hi), plain text without markup, so names can't break formatting. A test checks
  both languages have the same keys and placeholders.

## R8 · The webhook secret is derived
- **Decision:** `HMAC-SHA256(SECRET_KEY, "telegram-webhook:" + token)` in hex; `TELEGRAM_WEBHOOK_SECRET` can override it
  (CI uses that). So production needs **one** new secret, `TELEGRAM_BOT_TOKEN`. `TELEGRAM_BOT_USERNAME` defaults to
  `MalayOnlineClassesBot`.
- **Change to docs/10 §5,** which listed two secrets.

## R9 · A deploy registers the bot
- **Decision:** `manage.py telegram_setup`: `getMe` (the username must match), `setWebhook` with the secret,
  `allowed_updates: ["message", "my_chat_member"]`, `setMyCommands` in en and hi. `setup_site` calls it after its
  transaction, and every deploy runs `setup_site` (home-cloud Contract 7). No token: one line and done. A Telegram error
  prints a warning and exits 0 (FR-023).

## R10 · Who sees it
- **Decision:** `telegram.access.available_to(user)` = configured and (`TelegramSettings.open_to_members` or
  `user.is_staff`). It reaches the web as `telegram_available` on `GET me/`, so the `/me` card needs no extra request and
  moves nothing. The endpoints answer 404 when it is false.
- Someone already connected stays connected if the switch is turned off again, and can still stop or disconnect.

## R11 · The page watches for the result
- **Decision:** after Open Telegram, `/me/telegram` asks `GET me/telegram/` every 3 s while visible, for at most
  15 minutes or until the phone is verified, and once whenever the tab becomes visible again. The QR code is drawn in the
  browser with `import("uqr")` as `TwoFactor.tsx` does (the code is per person; the page is static).
- **Alternatives:** server-sent events or websockets: a new kind of connection for one page.

## R12 · Workspace
- Settings → **Telegram** is a `telegram` admin view (permission `telegram.manage_telegram`, given to Admin by
  migration): status from `getWebhookInfo` (3 s limit; "can't reach Telegram" instead of an error page), counts, the
  switch, the test message. Learners gains two filters in `workspace/learner_profiles.py`. The dashboard KPI row waits
  for slice 021, when the numbers mean something.

## R13 · The fake Telegram
- `TELEGRAM_FAKE` (dev and `ci.py`; `prod.py` forces it off): `FakeTransport` records calls in the Django cache so the
  api and worker containers share them; `manage.py telegram_fake` lists them and can make the next call answer 403 or
  429. E2E plays Telegram by posting updates to the real webhook with the CI secret, through Caddy.
