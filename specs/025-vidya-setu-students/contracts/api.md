# Contract: additions to `/api/v1/setu/` (Slice 025)

Refusals and their order as in 024. **D** = Head or Front desk.

| Method and path | Who | Answer |
|---|---|---|
| `GET open/{slug}/` | everybody | `{name, city, courses: [{id, name, about, subjects}], parts, agreement}` · 404 not open |
| `POST open/{slug}/registrations/` | member | 201 `{id}` · 400 by field · 409 `already_sent` (same child, still undecided), `too_many`, `course_gone` |
| `GET my/registrations/` | member | own ones that aren't accepted: institute, name, course, status, reason, `paused` |
| `GET, PUT, DELETE my/registrations/{id}/` | sender | PUT and DELETE while `new`, `contact` or `waiting` · 409 `already_decided`, `paused` |
| `GET my/students/` | member | `[{institute, phone, name, number, relation, status, course_name, batch: {name, days, starts, ends, room} or null}]` |
| `GET, POST join/{code}/` | member | `{institute, name}` (first name only) · POST `{relation}` → 204 · 404 · 409 `slip_gone`, `already_connected`, `self_taken` · 429 (20 an hour, both together) |
| `GET, POST institutes/{slug}/courses/` · `PATCH, DELETE …/{id}/` | D | 409 `in_use`, `name_taken` |
| `GET, POST institutes/{slug}/batches/` · `PATCH, DELETE …/{id}/` | D; a teacher gets own ones | with `taken` · 409 `in_use`, `name_taken`, `times` |
| `GET institutes/{slug}/batches/{id}/students/` | D, or its teacher | `[{number, name, photo}]`; the picture: `GET …/batches/{id}/photos/{photo}/` |
| `GET, PUT institutes/{slug}/form/` | D; PUT head | hidden keys, own questions, the whole form |
| `GET institutes/{slug}/registrations/?status=` | D | newest first, unopened for 2 days on top; `counts` |
| `GET institutes/{slug}/registrations/{id}/` | D | everything, `same_child: [number]`; sets `opened_at` |
| `POST …/registrations/{id}/{contact,waiting,accept,decline}/` | D | accept `{course, batch?, full_ok?}` · 409 `already_decided`, `batch_full` |
| `GET, POST institutes/{slug}/students/?q=&course=&batch=&status=&page=` | D | pages of 50 |
| `GET, PATCH, DELETE …/students/{id}/` | D; DELETE head, `?reason=` | PATCH `{answers}`, `{seat}` or `{left}` · 200 · 204 |
| `POST …/students/{id}/slip/` | D | PDF, the only time the code is shown |
| `DELETE …/students/{id}/access/{id}/` | D | 204 |
| `POST …/students/{id}/papers/`, `GET, DELETE …/papers/{id}/` | D | the file, `private, no-store` |
| `GET …/students/{id}/log/` | head | the last 100 |
| `GET …/students.csv` | head | UTF-8 with BOM, cells that start with `= + - @` are made harmless |
| `GET, PUT …/page/` · `POST …/page/send/` | head, page manager | `{state, reason, public, content, shown}` · 400 `teachers_agreed` · 409 `page_empty`, `page_unchanged`, `picture_gone` |
| `POST …/page/pictures/` · `GET …/page/pictures/{id}/` | head, page manager | multipart `{kind, file}` → `{id, width, height}` · 409 `too_many` |
| `GET open/{slug}/pictures/{id}/` | anybody | of the published page only, cached for an hour; `open/{slug}/` has `page` (or null) |
| `GET …/form.pdf?language=` · `GET …/students/{id}/form.pdf` | D | PDF |
