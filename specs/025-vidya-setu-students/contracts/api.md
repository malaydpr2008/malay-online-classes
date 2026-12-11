# Contract: additions to `/api/v1/setu/` (Slice 025)

Refusals and their order as in 024. **D** = Head or Front desk.

| Method and path | Who | Answer |
|---|---|---|
| `GET open/{slug}/` | everybody | `{name, city, courses: [{id, name, about, subjects}], form}` · 404 not open |
| `POST open/{slug}/registrations/` | member | 201 `{id}` · 400 by field · 409 `already_sent` (same child, still undecided) |
| `GET my/registrations/` | member | own ones: institute, name, course, status, reason |
| `GET, PUT, DELETE my/registrations/{id}/` | sender | while `new`, `contact` or `waiting` · 409 `already_decided` |
| `GET my/students/` | member | `[{institute, name, number, relation, course, batch: {name, days, starts, ends, room} or null}]` |
| `GET, POST join/{code}/` | member | `{institute, name}` (first name only) · POST `{relation}` → 200 · 404 · 429 |
| `GET, POST institutes/{slug}/courses/` · `PATCH, DELETE …/{id}/` | D (GET: teacher too, for names) | 409 `has_students` |
| `GET, POST institutes/{slug}/batches/` · `PATCH, DELETE …/{id}/` | D; a teacher gets own ones | with `taken` · 409 `has_students` |
| `GET institutes/{slug}/batches/{id}/students/` | D, or its teacher | `[{number, name, photo}]` |
| `GET, PUT institutes/{slug}/form/` | D; PUT head | hidden keys, own questions, the whole form |
| `GET institutes/{slug}/registrations/?status=` | D | newest first, unopened for 2 days on top; `counts` |
| `GET institutes/{slug}/registrations/{id}/` | D | everything, `same_child: [number]`; sets `opened_at` |
| `POST …/registrations/{id}/{contact,waiting,accept,decline}/` | D | accept `{batch?, full_ok?}` · 409 `already_decided`, `batch_full` |
| `GET, POST institutes/{slug}/students/?q=&course=&batch=&status=&page=` | D | pages of 50 |
| `GET, PATCH, DELETE …/students/{id}/` | D; DELETE head with `{reason}` | 200 · 204 |
| `POST …/students/{id}/slip/` | D | PDF, the only time the code is shown |
| `DELETE …/students/{id}/access/{id}/` | D | 204 |
| `POST …/students/{id}/papers/`, `GET, DELETE …/papers/{id}/` | D | the file, `private, no-store` |
| `GET …/students/{id}/log/` | head | the last 100 |
| `GET …/students.csv` | head | UTF-8 with BOM, cells that start with `= + - @` are made harmless |
| `GET …/form.pdf?language=` · `GET …/students/{id}/form.pdf` | D | PDF |
