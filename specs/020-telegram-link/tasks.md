# Tasks: Telegram link (Slice 020)

**Input**: spec, plan, research R1–R13, data-model, contracts/me-telegram.md, contracts/bot.md, quickstart.
**Tests**: required, first (constitution III). Commit per story: `feat: … (020 USx)`. Tested by CI only (owner,
2026-12-09). **Never edit** the existing auth specs and tests (SC-007).

## Phase 1: Setup
- [x] T001 `specs/020-telegram-link/validation.md` with sections CI, Budgets, Real phone (SC-001), Server, Owner
- [x] T002 App `apps/api/telegram/` in `INSTALLED_APPS`; settings `TELEGRAM_*` in `config/settings/base.py`, the fake on in `dev.py`, `ci.py`, `test.py`, forced off in `prod.py`; `urllib3` logger at WARNING; `.env.example`, `infra/docker/.env.prod.example`, `compose.ci.yml`

## Phase 2: Foundation (blocks every story)
- [x] T003 `accounts/models.py`: `User.verified_phone`, `phone_verified_at`, `phone_verified`; `ConsentRecord.action`, `text_version`, new purpose and sources; migration
- [x] T004 `telegram/models.py` per data-model.md; migration; permission `manage_telegram` for Admin; auditlog for `TelegramSettings`
- [x] T005 [P] `telegram/tests/test_client.py` (secrets included): error mapping; the token in no log or exception
- [x] T006 `telegram/client.py`, `telegram/fake.py`, `manage.py telegram_fake`
- [x] T007 [P] `telegram/tests/test_texts.py`: same keys and placeholders in en/hi; `telegram/texts.py`

## Phase 3: US1 · Connect and verify (P1) 🎯 MVP
**Independent test**: with the fake, connect an account, share the matching number, the page shows both.
- [x] T008 [P] [US1] `tests/test_webhook.py`: wrong or missing secret, no token, repeated update, 100 at once, handler error → 200 and `error`, group messages ignored, nothing of the content stored
- [x] T009 [P] [US1] `tests/test_linking.py`: consent needed, hash stored, expiry, single use, replaced code, Telegram account taken, two at once, stranger, account named with partly hidden email
- [x] T010 [P] [US1] `tests/test_phone.py`: with and without `+`, own, other's and missing `user_id`, empty profile, mismatch stores nothing, changed phone from `/me` and admin is unverified
- [x] T011 [US1] `telegram/access.py`, `linking.py`, `updates.py`, `messages.py` (`reply`), `tasks.py` (`telegram.send`)
- [x] T012 [US1] `telegram/api.py` (webhook, `GET me/telegram/`, `POST me/telegram/code/`), URLs, throttle; `MeSerializer` `phone_verified`, `telegram_available`; regenerate the client from CI
- [x] T013 [P] [US1] Vitest: polling starts, pauses when hidden, stops; no link without the tick
- [x] T014 [US1] `lib/me.ts`; `TelegramCard` on `/me`; `/me/telegram` page with `TelegramConnect` (tick, Open Telegram, QR, steps, live status); "Verified" beside the phone in `ProfileForm`; strings en/hi; route in `e2e/helpers/routes.ts`
- [x] T015 [US1] `e2e/telegram.spec.ts`: connect, verify, no-phone account saves the number and the banner goes, mismatch; `/hi`

## Phase 4: US2 · In control (P1)
**Independent test**: `/stop` then the test message → nothing is sent; on again → sent.
- [x] T016 [P] [US2] `tests/test_updates.py`: `/stop`, `/start`, switch, disconnect (three ways), block and unblock, a consent row for each, verified phone survives
- [x] T017 [P] [US2] `tests/test_send.py`: `to_member` closed when off, blocked, not connected, deletion requested, or changed between queue and send; 403, 429, retries; guard: `reply` is used only by `updates.py`
- [x] T018 [US2] Handlers; `to_member`; `PATCH` and `DELETE me/telegram/`
- [x] T019 [US2] `TelegramConnect`: switch, Disconnect (confirm), blocked note; `/me/privacy` shows Telegram consents, given and withdrawn
- [x] T020 [US2] `telegram/privacy.py`; export `format_version` 6; `accounts/tests/test_export_profile.py` and the tests that name the version; `telegram/tests/test_privacy.py`
- [x] T021 [US2] Beat: purge expired codes and updates older than 7 days
- [x] T022 [US2] E2E: stop in the bot → the switch is off on the page; on again; disconnect; connect again

## Phase 5: US3 · Check, then open (P1)
**Independent test**: an ordinary member sees no card; an Admin gets the test message and opens the switch; the member sees it.
- [x] T023 [P] [US3] `tests/test_access.py`, `test_setup.py` (no token, wrong bot, Telegram down → exit 0, commands in both languages), `test_admin.py` (Admin only, audit, status when Telegram is unreachable, test message obeys `/stop`)
- [x] T024 [US3] `manage.py telegram_setup`; `setup_site` calls it after its transaction
- [x] T025 [US3] Settings → Telegram: view, template, menu item
- [x] T026 [US3] `e2e/workspace-telegram.spec.ts`

## Phase 6: US4 · Learners (P3)
- [x] T027 [P] [US4] `workspace/tests/test_learners_telegram.py`: each filter alone and combined, CSV columns, no Telegram id, other roles refused
- [x] T028 [US4] `workspace/learner_profiles.py`, `learners.py`, `views.py`, templates; `seed_profiles` gives some members each state

## Phase 7: Wrap-up
- [x] T029 Docs: CLAUDE.md section, `docs/10` (§5, §6, R2 and R8 changes), `docs/03`, `docs/04`, `docs/09-ops.md` (token, replacing it, reading the status page)
- [ ] T030 `full-ci` green; results in validation.md; merge
- [ ] T031 home-cloud request (by PR): the owner types `TELEGRAM_BOT_TOKEN` on the server; outbound `api.telegram.org`; Cloudflare lets the webhook path through
- [ ] T032 The owner's phone test on the live site (quickstart), recorded in validation.md
- [ ] T033 Owner: lawyer's check (O3), grievance contact (O7), then **Open to all members**
