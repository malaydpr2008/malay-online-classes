# Tasks: Slice 026

**Before A** (bookkeeping of 024 and 025)
- [x] T000 Tick 024 T014 and 025 T013 (the owner tried both on 2026-12-11); roadmap row 025 ✅; 025 validation: delivery B
  live since 2026-12-11 17:31 UTC, its `main` run 48824626015 needed one repeat of the Lighthouse hi leg (77, 84, 100: noise)

**A · Receipts and the check**
- [x] T001 `models/documents.py`, migration 0005 with pair keys and the one-live-card index; `Series` kinds; tests of the pairs
- [x] T002 `words.py`: amounts in words in both languages, test against the typed list (R4)
- [x] T003 `documents.py`: settings, values per kind, make with numbers per financial year, cancel; threads and 31 March tests
- [x] T004 `api_documents.py`: settings, list, receipts, PDF, cancel, CSV; source, apart and no-sums tests (R9)
- [x] T005 `core/verify.py`, `GET /api/v1/check/{code}/`, `check` reserved; receipt PDF with QR, pictures in both languages
- [x] T006 Web: **Documents** (list, new receipt, settings, one document), `/check/[code]` and `/check`; texts en/hi
- [x] T007 E2E: settings → receipt → check → cancel → check; axe, screenshots; `full-ci`, merge, deploy

**B · Attendance**
- [x] T008 `attendance.py`: days, marks, who is on the list, the teacher's time, log, months; tests
- [x] T009 `api_attendance.py`: today, a day, its log, sheet PDF and CSV; `my/students` gains attendance and documents
- [x] T010 Web: **Today**, marking a day, the batch's attendance, the family's view; texts en/hi
- [x] T011 E2E: 30 students, 3 absent, under 30 s; a teacher's closed day; the parent's view; `full-ci`, merge, deploy

**C · Letters and cards**
- [x] T012 Letterhead for every paper, also the 025 form and slip (their pictures made again and looked at)
- [x] T013 Admission and "studies here" letters; cards one by one and the batch sheet, the earlier card cancelled
- [x] T014 Web: **Documents** on the student, **Identity cards** on the batch; E2E; `full-ci`, merge, deploy

**Close**
- [ ] T015 Docs (domain model, roles, routes, `docs/11` part 5, CLAUDE.md), validation, roadmap; the owner tries it with
  Shreeji (quickstart) and prints a card sheet on a real printer
