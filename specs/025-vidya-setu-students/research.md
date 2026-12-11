# Research: Slice 025

**R1 · The database refuses rows across institutes.** Django has no composite foreign keys on ordinary models. Each parent
table (`Course`, `Batch`, `Student`, `Person`) gets a unique `(institute, id)`. Each child's `ForeignKey` is made with
`db_constraint=False`, and the migration adds `FOREIGN KEY (institute_id, x_id) REFERENCES … (institute_id, id)
DEFERRABLE INITIALLY DEFERRED` by SQL. An empty `x_id` is allowed (MATCH SIMPLE). A test reads the models and PostgreSQL's
catalogue and fails for a reference between two tenant tables without this pair.

**R2 · One definition of the form.** `setu/form.py` lists the fields: key, part, kind, words in Hindi and English, must be
filled in or not, can be hidden or not. The API validates with it and sends it out; the website and the PDF draw from it. No
second list anywhere. An institute's choices are one row: hidden keys and up to 10 own questions.

**R3 · Columns and JSON.** What is searched or decided on is a column (name, born, phone, course, state, batch). The rest is
`details` (JSON), checked against R2 when written. Parents are up to two entries in it (name, relation, phone): as contacts
they need no table. `search` is one text column (name, number, phone digits), filled on save. Among 2,000 rows of one
institute a plain `icontains` is fast enough; no trigram index.

**R4 · Registration becomes a student.** Accepting locks the registration, makes the `Student` and connects the sender. The
registration keeps its state and points at the student; its `details` are emptied, so the child's data exists once.

**R5 · Numbers.** `Series (institute, kind, year, last)` is locked with `select_for_update` in the same transaction. Numbers
look like `2027-0001` and are never used again. Slice 026 uses it for receipts.

**R6 · Alerts.** Telegram and email through `notify._tell`. Heads and front desk get Telegram; the first three heads get the
email; after 30 registrations in a day no more emails. Texts name the institute and the count, never the student.

**R7 · Slip code.** 8 characters of 32 that can't be mistaken (no 0 O 1 I), shown as `ABCD-EFGH`: 40 bits, one live code per
student, HMAC in the database, 20 requests an hour per person (looking and connecting are one each, so ten slips). The QR
holds `/setu/join/{code}`, and a tap on it opens the same.

**R8 · PDF: WeasyPrint.** It shapes Devanagari through Pango and HarfBuzz, and takes HTML and CSS that we can read. Needs
`libpango-1.0-0`, `libpangoft2-1.0-0` and `libharfbuzz-subset0` in the image. Fonts are the ones of `sharing/fonts`. Its
fetcher opens nothing but these files, so a text typed by somebody can't load an address. *Printing from the browser* was
considered: on phones it is hard to find, and WhatsApp needs a file. *ReportLab* doesn't shape Hindi. QR: `segno` (pure
Python, no dependency).

**R9 · Photos and papers stay in PostgreSQL** for now: photo at most 480 px (sharp at passport size, and a batch of them opens fast), papers 1,600 px or a PDF of at most 2 MB, five
per student. 300 students are about 150 MB. A private folder needs a change on the server and in its backup; decided in 031.

**R10 · The student's history** is its own table `StudentLog`, not `Record`: it goes with the student. Opening a record is
written once per person, student and hour.

**R11 · Agreement.** Under 18 (by date of birth, on the day in India) the form needs a parent's name and the tick. Stored:
the version of the words, who, when. The words are ours until the lawyer has looked (docs/11 part 9).

**R12 · The open address.** `GET setu/open/{slug}/` answers without sign-in: name, city, courses that are shown, the form.
Only for an open institute. Everything that writes needs a signed-in member.

**R13 · Who sees what.** Head and Front desk: everything here. Teacher: own batches with name, number, photo. Page manager:
none of it. The rule is `needs` on the view, as in 024, and for teachers a separate address, so that one serializer can't leak.
