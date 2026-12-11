# Contract: additions to `/api/v1/` (Slice 026)

Refusals and their order as in 024: no place → 404, gate → 403 with `gate`, paused → 409 `paused`. **D** = Head or Front desk.
Under `/api/v1/setu/` unless the path starts with `/`.

| Method and path | Who | Answer |
|---|---|---|
| `GET, PUT institutes/{slug}/documents/settings/` | D; PUT head | `{signer_name, signer_title, receipt_note, kinds}` |
| `GET institutes/{slug}/documents/?kind=&q=&month=&cancelled=&page=` | D | pages of 50: `{id, kind, number, date, name, student, cancelled}`; **no amount sums, no totals** |
| `POST institutes/{slug}/documents/receipts/` | D | `{student?, received_from, purpose, rupees, way, reference?, date?, language}` → 201 `{id, number}` · 400 by field · 409 `kind_off`, `no_signer` |
| `POST institutes/{slug}/students/{id}/documents/{admission,studies,card}/` | D | `{language?, purpose?, start?, valid_until?}` → 201 `{id, number}` · 409 `kind_off`, `no_signer`, `no_batch`, `valid_until` (a card: today to two years ahead) |
| `POST institutes/{slug}/batches/{id}/cards/` | D | `{valid_until, language}` → PDF of all active students (one new card each, earlier ones cancelled) · 409 `empty` |
| `GET institutes/{slug}/documents/{id}/` · `GET …/{id}.pdf` | D | the row with `values` · the PDF |
| `POST institutes/{slug}/documents/{id}/cancel/` | head | `{reason}` → 200 · 409 `already_cancelled` |
| `GET institutes/{slug}/receipts.csv?from=&to=` | head | rows only, UTF-8 with BOM, harmless cells (025) |
| `GET institutes/{slug}/today/` | D, teacher (own) | `[{batch: {id, name, starts, ends, room}, students, marked, absent}]` |
| `GET, PUT institutes/{slug}/batches/{id}/days/{date}/` | D, or its teacher | GET `{students: [{id, number, name, photo, present or null}], saved_by, saved_at, closed}` · PUT `{absent: [student ids]}` → 200 · 409 `day_closed` (teacher after the next day), `future`, `not_in_batch` |
| `GET institutes/{slug}/batches/{id}/days/{date}/log/` | D | the changes of that day |
| `GET institutes/{slug}/batches/{id}/attendance.pdf?month=&language=` · `…/attendance.csv?month=` | D, or its teacher (PDF only); CSV head | A4 landscape · rows only |
| `GET my/students/` | member | each student gains `attendance: [{month, marked, present, absent_days}]` (2 months) and `documents: [{id, kind, number, date}]` |
| `GET my/students/{id}/documents/{doc}.pdf` | connected student or parent | the PDF · 404 otherwise, also when cancelled |
| `GET /api/v1/check/{code}/` | anybody | `{issuer, kind, number, date, valid, cancelled_on}` · 404 `{}` the same for every unknown code · 429 after 30 an hour by address · `Cache-Control: no-store` (as built: a cancelled paper must not read valid from a cache; the server keeps its own answer 300 s and forgets it on cancel). A card after its `valid_until` answers `valid: false` with `cancelled_on: null` |

Kinds of `kind`: `receipt`, `admission`, `studies`, `card`. Ways: `cash`, `upi`, `cheque`, `bank`, `other`.

**Web routes**: `setu/[slug]/today` (also the work area's first screen for a teacher), `setu/[slug]/batches/[id]/days/[date]`,
`setu/[slug]/documents` (list, new receipt, settings), `setu/[slug]/documents/[id]`, student page gains **Documents**,
each batch under **Courses** gains **Attendance** and **Identity cards**, `setu/my/[id]` gains attendance and documents, `check/[code]` (public,
outside `setu`, `noindex`) and `check` (type a code).
