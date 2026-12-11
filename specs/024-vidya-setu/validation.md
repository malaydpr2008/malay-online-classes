# Validation Record: Vidya Setu opens (Slice 024)

Built as slices 019 to 023 were: the code is written on the first PC, every check runs on GitHub's CI.

| Criterion | Measured by | Status |
|---|---|---|
| SC-001 application in under 3 minutes | `e2e/setu.spec.ts` (the whole way); the owner on a phone | ✅ CI; owner ⏳ |
| SC-002 invitation to inside in under 2 minutes | the same | ✅ CI; owner ⏳ |
| SC-003 every address as a person of another institute | `test_apart.py`, `test_source.py` | ✅ |
| SC-004 existing account tests unchanged | CI; only the list of keys and the export's version number changed | ✅ |
| SC-005 home page script budget | CI (bundle budget, Lighthouse) | ✅ |

## CI
- Quick loop (API: setu, telegram, workspace, accounts, profiles; E2E: `setu`, `admin-workspace`): run 48770977892, all
  jobs passed. Before it: one too strict header check, two type notes, three lint findings, two locators of the new E2E.
- Screenshots of every page (owner, head, colleague) were looked at. Found there and repaired: the dashboard's quick
  actions showed a large icon and no words (since slice 018c; `admin-workspace.spec.ts` now measures them), and the
  Telegram step called itself optional.

## Full run, merge, deploy
- Full run 48772359802 (3 E2E shards, 16 Lighthouse legs): all 22 jobs passed. Merged as PR #44; `main` run 48784583379 passed.
- Live since 2026-12-11 13:40 UTC as `v2026.12.11-4`. Watched from outside during the deploy: no error page, slowest page 9 s.
  Afterwards: `/vidya-setu` (en, hi) and `/setu` answer, `/api/v1/setu/` asks for sign-in.
- The owner opened Shreeji Tutorials on the real site on 2026-12-11: "everything is working" (T014).
