# Implementation Plan: Telegram link (Slice 020)

**Branch**: `020-telegram-link` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

## Summary

A new app `telegram` owns the bot: a thin client, a webhook, one-time connect codes, the member's connection and its
consent. `/me` gains a card, `/me/telegram` the steps, the live status, the updates switch and Disconnect. Settings →
Telegram shows whether it works and opens it to all members; until then only staff see it, and with no token nobody
does. Decisions: [research.md](research.md).

## Technical Context

**Stack**: Python 3.13, Django 5.2, DRF, Celery, Wagtail 8.1; Next.js 16, TypeScript strict. **No new package or
service.** `uqr` and `requests` are already used.

**Storage**: PostgreSQL: `accounts` migration (2 fields on `User`, 2 on `ConsentRecord`), new app `telegram` (4 tables).

**External**: `api.telegram.org` from the api and worker containers (outbound); Telegram → `/api/v1/telegram/webhook/`
through the tunnel.

**Testing**: pytest, Vitest, Playwright; the fake Telegram everywhere. The real one is met only by the owner's
acceptance on the live site. Code is written on the first PC, tested by CI (owner, 2026-12-09).

**Scale**: thousands of members; 100 updates at once (SC-006).

## Constitution Check

| Principle | How this slice meets it |
|---|---|
| I. API-first | All rules in the API (`available`, codes, matching, consent); web uses the generated client. The webhook is machine-only, outside the schema |
| II. Vertical slice | Spec → plan → tasks; each story is DB → API → UI → tests |
| III. Test-first | Linking, matching, consent and the send door have pytest first; US1–US3 have E2E |
| IV. Bilingual | Bot texts and `me.telegram.*` in en/hi, parity tested |
| V. Fast, accessible | Account pages only; nothing in the shell; `uqr` loads on demand; axe on `/me/telegram` |
| VI. Private | One secret, server only; no content, foreign numbers or raw updates stored; consent given and withdrawn; export and deletion; staff never see the Telegram id |
| VII. Ops | No new service; registration inside the existing deploy step; failure is visible and harmless |
| VIII. Simple | No bot framework, no second secret, no sockets |
| IX. Automate | `telegram_setup`, `telegram_fake` |

No violations; no complexity to track.

## Tests that prove each acceptance criterion

| Spec | Test |
|---|---|
| US1; FR-004–011; SC-002 | `telegram/tests/test_linking.py`, `test_phone.py` (with/without `+`, own/other/missing `user_id`, empty profile, mismatch, later change from `/me` and admin); `e2e/telegram.spec.ts` |
| US2; FR-012–016; SC-003 | `test_updates.py`, `test_send.py` (every closed door, 403, 429, retries), `accounts/tests/test_export_v6.py`; E2E stop/switch/disconnect |
| FR-017, 018; SC-006 | `test_webhook.py` (secret, repeats, 100 at once, bad update, nothing stored) |
| FR-019; SC-004 | `test_secrets.py` (token and phone in no log or exception); `test_privacy.py` (every `/api/v1/` GET as another member) |
| FR-021 | `core/tests` production settings: the fake is off |
| US3; FR-003, 022, 023 | `test_access.py`, `test_admin.py`, `test_setup.py`; E2E staff-only then open |
| US4; FR-024 | `workspace/tests/test_learners_telegram.py` |
| FR-001, 027; SC-007 | Existing auth specs untouched; CI Lighthouse (`full-ci`) |
| SC-001 | The owner's phone on the live site (quickstart), recorded in validation.md |

## Project Structure
```
apps/api/telegram/     client, fake, texts, access, linking, updates (webhook handlers), messages, tasks, api, models,
                       privacy, admin_views, wagtail_hooks, apps, migrations/, templates/telegram/,
                       management/commands/{telegram_setup,telegram_fake}, tests/
apps/api/accounts/     models (+fields), privacy (v6), serializers; migrations/0007
apps/api/workspace/    learner_profiles, learners, views, templates
apps/api/core/         setup_site (calls telegram_setup); config/settings, config/urls
apps/web/src/          app/[locale]/(site)/me/telegram/page.tsx, components/account/{TelegramCard,TelegramConnect}.tsx,
                       lib/me.ts, components/account/PrivacyPanel.tsx; messages en/hi
apps/web/e2e/          telegram.spec.ts, workspace-telegram.spec.ts
infra/docker/          .env.prod.example (+TELEGRAM_BOT_TOKEN), compose.ci.yml; .env.example; docs/09-ops.md
```

## Delivery order
1. Foundation + **US1**, then **US2**: the bot works end to end with the fake.
2. **US3**: the staff page, the switch, registration on deploy.
3. **US4**: Learners.
4. Wrap-up: docs, `full-ci`, the home-cloud request, the owner's phone test.

## Risks
- **Cloudflare blocks Telegram's calls** (bot protection): the request to the server side asks to check it; Settings →
  Telegram shows Telegram's own last error, so it can't fail silently.
- **The first PC can't run anything**: each story is checked by CI; expect a few rounds for types and the API client.
- **Sharing a phone isn't possible on Telegram Web**: the page says to use the phone app.
- **Texts change after the lawyer's check**: they live in one file each; a changed consent text raises
  `TELEGRAM_CONSENT_VERSION`.
