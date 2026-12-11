# Validation Record: Courses, registration and students (Slice 025)

Built as slice 024 was: the code is written on the first PC, every check runs on GitHub's CI.

| Criterion | Measured by | Status |
|---|---|---|
| SC-001 a parent registers in under 5 minutes | `e2e/setu.spec.ts` (the whole way); the owner on a phone | ✅ CI; owner ⏳ |
| SC-002 registration to student in under 1 minute | the same | ✅ CI; owner ⏳ |
| SC-003 other institutes find nothing; PostgreSQL refuses | `test_apart.py`, `test_students.py` | ✅ |
| SC-004 numbers without gaps | `test_registering.py`: fifty accepted by eight threads | ✅; 200 sent at once ⏳ |
| SC-005 search among 2,000 students under 300 ms | on the server | ⏳ |
| SC-006 Hindi in the PDFs | `test_pdf.py`: six pages compared with looked-at pictures | ✅ |
| SC-007 account tests unchanged, home page budget | CI; only the export's version number changed | full run ⏳ |

## CI, delivery A1
- Quick run 48787488259 (API: setu, telegram, workspace, accounts, profiles; E2E: `setu`): all jobs passed.
- Found on the way and repaired: correcting a registration asked for the parent's agreement again; phone links were
  smaller than 24 px; answers to a field the institute hides later would have been lost when a student is changed.
- Screenshots of the office's, the parent's and the open page were looked at.

## CI, delivery A2
- Quick run 48792087676: everything passed except the six pictures, which didn't exist yet. They were made by this run, looked
  at, and are now in `apps/api/setu/tests/pictures/`. After a deliberate change of a PDF, look at `<name>-now.png` and keep it.
- The QR of both slips was read from these pictures by a program: it leads to `/setu/join/{code}`, in Hindi to `/hi/…`.
- The E2E takes the address out of the downloaded slip and uses it as a second parent: it works once.
- Changed while building: the photo is kept at 480 px instead of 800 (a teacher's batch opens fast on mobile data); the slip can
  be tapped, because a PDF that comes on WhatsApp can't be scanned by the phone that shows it.

## CI, delivery B
- Quick run 48795915852: API (1,224 tests), Contract and the E2E passed; two guards of the web refused a plain white behind the
  logo and a type taken from the wrong place. Both repaired.
- Screenshots of the editor, the public page in both languages and the owner's check were looked at.
- The full run of PR #45 found that the open page wasn't explained to the lost content guard. The quick run includes this guard
  now. Quick run 48797596938 after these repairs: all jobs passed.

## Full runs, merges, deploys
- A1 and A2: full run 48797555551 of PR #46 (3 E2E shards, 16 Lighthouse legs), all jobs passed. PR #46 holds all of PR #45, so
  both went in with one merge; `main` run 48810771004 passed. PR #45's own run was cut off at the 25-minute limit of one E2E
  shard after slow downloads, no test had failed; the limit is 35 minutes now.
- Live since 2026-12-11 16:20 UTC as `v2026.12.11-5`. Watched from outside during the deploy: no error page, slowest page 9.2 s.
- B: live since 2026-12-11 17:31 UTC (PRs #47 and #49, `v2026.12.11-6`, then `v2026.12.12`). Its `main` run 48824626015
  needed one repeat of the Lighthouse hi leg (scores 77, 84, 100 across the three passes: noise of the runner).
- The owner tried 024 and 025 on the real site on 2026-12-11: "everything is working".
