# Research: Slice 026

**R1 · One table for every document.** `IssuedDocument` holds receipts, letters and cards: kind, number, check code,
language, `values` (JSON, everything the paper prints, copied when it is made), the student or none, who made it, cancelled
or not. The PDF is drawn again from `values` at each download, never stored: a cancelled paper then prints with "Cancelled"
across it, and a later change of the template reaches old papers in form, never in content. The head's name and title are
copied into `values` too, so a letter keeps the name of the head who signed it. Only the logo is the current one (pictures
are big, and an old logo proves nothing).
*A table per kind* was considered: four tables with the same numbering, cancelling and check. The kinds differ only in
`values`, checked by one schema per kind in `documents.py`.

**R2 · Numbers per financial year.** `Series` of slice 025 gets the kinds `receipt`, `admission`, `studies`, `card` and keeps
its `year`, which for these kinds is the year in which the financial year starts (2027 for 2027-28). `numbers.next_number`
gets the year from outside: from the receipt's date, so a receipt dated 31 March saved on 2 April gets 2026-27's next number
(spec edge case). The lock on the `Series` row in the same transaction keeps numbers without gaps (025 R5, measured with
eight threads). Student numbers stay as they are (calendar year).

**R3 · The check code.** 10 characters of the slip's 32 (no 0 O 1 I): 50 bits, shown `ABCDE-FGHJK`, generated with
`secrets`, unique in the table (a collision is tried again). Kept in plain text: it is meant to be read by anybody holding
the paper, and it opens only the five public facts. The QR holds `{SITE_URL}/check/{code}`.
**Made for reuse:** the address `/check/{code}` and the API `GET /api/v1/check/{code}/` are not under `setu`. A small module
`core/verify.py` keeps a list of lookups (`core/checks.py` is Django's system checks); `setu` registers one at start. The later certification system registers its own,
with its own codes in the same alphabet, and the page needs no change. The answer's shape is `{issuer, kind, number, date,
valid, cancelled_on}`; `check` joins `RESERVED_SLUGS`; `issuer` is a name, never an address of the institute. Anonymous, `ScopedRateThrottle` 30 an hour by
address (the address lives only in the cache, as for the other throttles), `noindex`, cached for 5 minutes. A cancellation
clears that cache.

**R4 · Amount in words.** Our own function, no package: English with the Indian counting (thousand, lakh, crore), Hindi with
a table of the 100 words from एक to निन्यानवे (Hindi numbers under 100 aren't regular) plus सौ, हज़ार, लाख, करोड़. The table is
checked by a test against a list we typed from a dictionary for 1–100 and some round numbers. Whole rupees only
(1 to 10,00,000): no paise on a receipt.

**R5 · Attendance rows.** `ClassDay (batch, day, saved_by, saved_at)`, unique per batch and day, and `Mark (class_day, student,
present)`, unique per day and student. Saving a day replaces its marks in one transaction and adds one `ClassDayLog` line
(who, when, how many absent; for a correction the numbers of the students whose mark changed). Absent ones are 1 in 10:
storing every mark keeps "18 of 20 days" a count of rows, and 300 students × 250 days is 75,000 rows a year, small.
**Who is on a day's list:** a day not yet saved lists the batch's active students today; a saved day lists those marked then,
plus students of the batch now who weren't (shown as "not marked"). The batch history of a student isn't kept elsewhere, so
the marks are the history.
**The teacher's time:** until 23:59 of the next day in India; after that the API answers 409 `day_closed` to a teacher.

**R6 · Today.** `GET institutes/{slug}/today/` answers the batches whose `days` hold today's weekday, for a teacher only their
own: name, times, room, students, marked or not. Asked on opening the work area; no counting in the background.

**R7 · Identity cards.** One card is a PDF page of 85.6 × 54 mm. The batch sheet is A4 with 10 cards (2 × 5) and thin cutting
lines; WeasyPrint draws both from the same card template. A new card for a student cancels the earlier live card in the same
transaction (`reason = "new card"`), so each student has at most one valid card. The photo is the 480 px one of 025 (300 dpi
at 25 × 32 mm needs 300 × 380: enough). Valid until: typed for the batch sheet, default 31 March of the running financial year.

**R8 · Letterhead.** One template part for all papers: logo (the live public page's logo, if any), name, address, phone. The
025 form and slip get the same head. Fonts and the closed fetcher of 025 R8 stay; the logo is handed in as a file like the
photo.

**R9 · No sums.** There is no aggregate over `IssuedDocument.values` in code: `test_source.py` refuses `Sum(`, `aggregate(`
and `annotate(` in the documents module and its API, and a contract test looks for `total` in the schema of the receipt
addresses. The Excel list is rows only.

**R10 · Families' view.** `GET my/students/` (025) gains `attendance` (this and last month: days marked, days present, the
absent days) and `documents` (kind, number, date, id; not cancelled; only with the student set). The PDF for a family:
`GET my/students/{id}/documents/{doc}.pdf`, through `StudentAccess`, the same 404 for everything else.

**R11 · Deleting.** A student deleted by a head takes their marks with them (CASCADE); documents keep their `values` and lose
the link (`SET_NULL`, done by Django before the delete, so the composite key isn't asked to set `institute` to null).
Leaving the service (031) deletes everything after 90 days, and the check then answers "No document".

**R12 · Records.** `Record` gains `document_made`, `document_cancelled` (kind and number, never a name or an amount),
`documents_set` (settings changed), `receipts_downloaded`, `attendance_downloaded`. Marking attendance is not a `Record`
(daily; it has `ClassDayLog`). Downloading a single PDF isn't recorded: families do it often and it reveals nothing new.
