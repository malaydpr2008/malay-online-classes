# Implementation Plan: Courses, batches, registration and students (Slice 025)

**Branch**: `025-vidya-setu-students` | **Date**: 2026-12-11 | **Spec**: [spec.md](spec.md)

## Summary
The daily work of an institute, on the frame of 024: courses and batches, a registration form that exists once, students with
numbers, slips and parents, and PDFs in Hindi and English. Then the public page with the owner's check. Decisions:
[research.md](research.md). Rows: [data-model.md](data-model.md). Addresses: [contracts/api.md](contracts/api.md).

## Technical Context
As 024, plus two packages (`weasyprint`, `segno`) and three small system libraries in the API image (R8). No new service,
volume, variable or secret. **Testing**: GitHub CI only.

## Constitution Check
| Principle | How this slice meets it |
|---|---|
| I. API-first | The form itself comes from the API; states, seats and numbers are decided there |
| III. Test-first | States, seats, numbers, codes, agreement, tenancy have pytest, the parallel ones with real threads |
| IV. Bilingual | Form words, PDFs, alerts in both; Hindi PDFs compared as pictures |
| V. Accessible | Form with labels, errors and one column at 360 px; axe in E2E |
| VI. Private | R1, R10, R11, R13; alerts without names; the child's data exists once (R4) |
| VIII. Simple | No Guardian table, no file store, no search index (R3, R9) |

## Structure
`apps/api/setu/`: `models/` (package), `form.py`, `courses.py`, `registrations.py`, `students.py` (rules), `pdf.py`,
`api_students.py` (institute side), `api_members.py` (who registers), `shapes.py` (serializers), templates `setu/pdf/*.html`.
`apps/web`: `components/setu/*` grows by Courses, Registrations, Students, RegisterForm, MyStudents;
routes `institutes/[slug]`, `setu/my/[id]`, `setu/join/[code]`, `setu/[slug]/{courses,registrations,students,form}`.

## Deliveries (one pull request each)
1. **A1** models, courses, batches, form, registration, students, the sender's and student's view.
2. **A2** slips, PDFs, papers, history, download.
3. **B** the public page and the owner's check.

## Risks
- **Children's data in the wrong hands**: R1 with two tests, alerts without names, looks recorded, no addresses for others.
- **WeasyPrint and memory**: one page takes some 60 MB for a moment; made in the request, one at a time per worker.
- **The form is too long on a phone**: four parts, the must-fill ones first; SC-001 is measured by the owner.
