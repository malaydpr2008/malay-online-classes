# Implementation Plan: Documents and attendance (Slice 026)

**Branch**: `026-vidya-setu-documents` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

## Summary
The papers an institute gives out (receipts, letters, identity cards), each numbered per financial year, fixed once made,
cancelled but never changed, with a QR that anybody can check; and attendance marked on a phone in seconds, with a monthly
sheet and a short view for families. No sums, no dues, no payment details. No certificates: the numbering and the check are
built so that the later certification system reuses them. Decisions: [research.md](research.md). Rows:
[data-model.md](data-model.md). Addresses: [contracts/api.md](contracts/api.md).

## Technical Context
As 025: Django 5.2 + DRF in `apps/api/setu`, Next.js 16 in `apps/web`, WeasyPrint and segno already in the image. No new
package, service, volume, variable or secret. One new route outside `setu` (`/check`), one new module in `core`
(`verify.py`). **Testing**: GitHub CI only (owner, 2026-12-09); no local builds.

## Constitution Check
| Principle | How this slice meets it |
|---|---|
| I. API-first | Numbers, amounts in words, who may mark or cancel, the teacher's time: all decided in the API; the web shows answers |
| II. Slices | Spec, plan, tasks here; three deliveries, each live by itself |
| III. Test-first | Numbers with threads and across 31 March, words for amounts, frozen values, cancel, the teacher's time, the check's sameness, tenancy: pytest first |
| IV. Bilingual | All screens, PDFs and amounts in words in Hindi and English; PDFs compared as pictures |
| V. Accessible, fast | Attendance as large toggle buttons with names read out and a count of absent ones; axe in E2E; 360 px. Only `/check` is public: a server page without client code; the home budget is untouched |
| VI. Private | The check shows five facts and no person; families see only their own; teachers no documents; no sums (R9) |
| VII. Operations | No new service, volume or secret; records for made, cancelled and downloaded lists, `ClassDayLog` for every save |
| VIII. Simple | One document table, values as JSON, PDFs drawn again instead of stored, no stamp pictures, no offline storage |
| IX. Automate | The letterhead, numbering and check are one part each, used by every paper and later by certificates |

## Structure
`apps/api/setu/`: `models/documents.py`, `documents.py` (kinds, values, make, cancel), `words.py` (amounts in words),
`attendance.py` (days, marks, the teacher's time, months), `api_documents.py`, `api_attendance.py`, templates
`setu/pdf/{letterhead,receipt,admission,studies,card,cards,attendance}.html`; `numbers.py` takes a kind and a year.
`apps/api/core/verify.py` and `GET /api/v1/check/{code}/`.
`apps/web`: `components/setu/*` grows by `Today`, `DayMarks`, `Documents`, `ReceiptForm`, `DocumentPage`,
`DocumentSettings`; `StudentPage`, `Courses` and `MyStudents` get their new parts; route `app/[locale]/(site)/check/…`.
The work area's menu gains **Today** (first) and **Documents** (Head, Front desk).

## Deliveries (one pull request each, in this order)
1. **A** settings, documents table, numbering per financial year, receipts, cancel, list and CSV, the check page.
2. **B** attendance: Today, marking, corrections, the monthly sheet and CSV; what families see.
3. **C** letterhead for every paper (form and slip too), admission and "studies here" letters, identity cards and the sheet.

## Tests that prove the criteria
| Criterion | Test |
|---|---|
| SC-001 receipt in under 1 minute | `e2e/setu-documents.spec.ts`: from the menu to the downloaded PDF; the owner at the desk |
| SC-002 30 students in 30 s | the same file: 30 seeded students, 3 taps and Save, the time measured; the owner on a phone |
| SC-003 numbers | `test_documents.py`: 50 receipts by 8 threads; dates on both sides of 1 April at once |
| SC-004 apart | `test_apart.py` and `test_source.py` list the new tables and addresses |
| SC-005 PDFs | `test_pdf.py`: 12 new pictures (6 papers × 2 languages), QR read back from each |
| SC-006 no sums | `test_source.py` (R9) and a contract test over `schema.yml` |
| SC-007 budgets | CI as always |

## Risks
- **A wrong number on a legal paper**: the lock of 025 R5, measured with threads; numbers are never given back.
- **The QR check is used to guess documents**: 50 random bits, the same answer for every unknown code, a limit by address.
- **A teacher's network in the classroom**: one request per day saved, taps stay on screen when it fails.
- **Cards that don't fit the cutter**: the sheet is checked by the owner with a real printer before C goes live.
