# Validation Record: Telegram link (Slice 020)

Built as slice 019 was: the code is written on the first PC, every check runs on GitHub's CI (no local build, test or
Docker run there).

## Summary: success criteria

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 connect and verify on a real phone | < 30 s | Owner's phone test on the live site, 2026-12-10: steps done; not timed | ✅ works, time not measured |
| SC-002 foreign or different numbers | 0 verified or stored | `telegram/tests/test_phone.py` (tables and log searched), `e2e/telegram.spec.ts` | ✅ |
| SC-003 no messages after stop, block, deletion request | 0 | `telegram/tests/test_send.py`, including between queue and send | ✅ |
| SC-004 no leaks | 0 responses, 0 log lines | `telegram/tests/test_privacy.py` (every `/api/v1/` GET), `test_client.py` (token) | ✅ |
| SC-005 page shows the connection | ≤ 5 s | asserted in `e2e/telegram.spec.ts`; the page asks every 3 s | ✅ |
| SC-006 100 updates at once | each once, < 1 s | `telegram/tests/test_webhook.py` | ✅ |
| SC-007 sign-up untouched, budgets | no change | auth specs and tests not edited; all 16 Lighthouse legs | ✅ |

## CI

**Merged on run 48468470379 (`5aae7da`, PR #34, merge `4efc1f8`), every job green:** API 2,501 tests · Web 824 unit
tests, lint, types, i18n, build · Contract · E2E 784 passed over the three shards (one flaky, `cms-publish.spec.ts`,
passed on retry) · Lighthouse 16 of 16. Search dialog alone: opens 601–648 ms (limit 1,000), results 320–349 ms.

Earlier full run 48458935634 (`a0ea2a7`): API, Web, Contract and all 16 Lighthouse legs passed; E2E failed on two tests.
- `telegram.spec.ts`, the updates switch: a real flaw, it moved back until the API answered. Fixed (shown at once, put
  back when refused; unit test added).
- `search-palette.spec.ts` SC-005, search dialog open 1,083 / 1,004 ms against 1,000 ms. Not from this slice (nothing
  added to public pages): in 28 runs since 2026-12-07 single opens range 653–2,099 ms on every branch, because a second
  worker shares the runner. **The limit is unchanged**; tests tagged `@alone` now run by themselves after the suite.

## Budgets

Nothing about Telegram is on a public page: the card and page are account routes, the QR encoder loads only after the
tick.

## Real phone (SC-001)

2026-12-10, live site, the owner's own phone and staff account: Settings → Telegram says the bot receives messages, and the
owner reports the connect steps (tick, Start, share the number) done. The time was not measured.

## Server

Requested in home-cloud's `docs/07-coordination.md` (R32, its PR #52 adds the setting): the token (typed by the owner on the server), outbound
`api.telegram.org`, and the webhook path through Cloudflare.

## Owner

Before **Open to all members**: the lawyer's check of the texts (O3) and the grievance contact (O7).
