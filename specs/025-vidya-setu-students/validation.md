# Validation Record: Courses, registration and students (Slice 025)

Built as slice 024 was: the code is written on the first PC, every check runs on GitHub's CI.

| Criterion | Measured by | Status |
|---|---|---|
| SC-001 a parent registers in under 5 minutes | `e2e/setu.spec.ts` (the whole way); the owner on a phone | ✅ CI; owner ⏳ |
| SC-002 registration to student in under 1 minute | the same | ✅ CI; owner ⏳ |
| SC-003 other institutes find nothing; PostgreSQL refuses | `test_apart.py`, `test_students.py` | ✅ |
| SC-004 numbers without gaps | `test_registering.py`: fifty accepted by eight threads | ✅; 200 sent at once ⏳ |
| SC-005 search among 2,000 students under 300 ms | on the server | ⏳ |
| SC-006 Hindi in the PDFs | delivery A2 | ⏳ |
| SC-007 account tests unchanged, home page budget | CI; only the export's version number changed | full run ⏳ |

## CI, delivery A1
- Quick run 48787488259 (API: setu, telegram, workspace, accounts, profiles; E2E: `setu`): all jobs passed.
- Found on the way and repaired: correcting a registration asked for the parent's agreement again; phone links were
  smaller than 24 px; answers to a field the institute hides later would have been lost when a student is changed.
- Screenshots of the office's, the parent's and the open page were looked at.
