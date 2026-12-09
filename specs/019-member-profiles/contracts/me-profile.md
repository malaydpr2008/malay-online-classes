# Contract: member endpoints (Slice 019)

All under `/api/v1/me/`, session auth, CSRF on writes, `Cache-Control: private, no-store`. Language from the
request (as today). Generated into OpenAPI; the web calls them through `@/lib/me`.

## `GET session/` (exists) — one new field
```json
{ "user": { "full_name": "…", "email": "…", "avatar_url": null, "can_admin": false, "ask_phone": true } }
```
`ask_phone`: no phone and Later never chosen. Visitors: `{"user": null}` (unchanged).

## `GET /` and `PATCH /` (exist)
- `GET` adds `bio`, `phone_prompt_later` (bool), `details_note_dismissed` (bool); `date_joined` is already there.
- `PATCH` accepts `bio` (≤ 160) in addition to `full_name`, `phone`, `preferred_language`. `phone` is normalised
  (research R3); invalid → `400 {"phone": ["…"]}` (unchanged shape).

## `POST prompts/` (new)
Request `{"prompt": "phone_later" | "details_note"}` → `204`. Idempotent: the first time is kept. Throttle
`AccountWriteThrottle`. Unknown prompt → `400`.

## `GET profile/` (new)
```json
{
  "questions": [
    { "key": "i-am", "kind": "choice", "label": "I am a", "hint": "",
      "max_length": null, "shown_if": null,
      "choices": [ { "key": "student", "label": "Student" } ] },
    { "key": "class", "kind": "choice", "label": "Class / course / exam", "hint": "",
      "shown_if": { "question": "i-am", "choice": "student" }, "choices": [ … ] },
    { "key": "subjects", "kind": "subjects", "label": "Subjects of interest", "choices": [ { "key": "<translation_key>", "label": "Mathematics" } ] }
  ],
  "answers": { "i-am": ["student"], "city": "Dungarpur" }
}
```
Active questions in order; labels in the request language (Hindi blank → English). `answers`: text kinds as a
string, choice kinds as a list of keys; answers to archived questions are not sent here (they are in the export).

## `PUT profile/` (new)
Request `{"answers": {"<key>": "<text>" | ["<choice key>", …] | null}}`: only the keys sent change; `null`, `""`
or `[]` clears. `200` with the same body as `GET`. Errors `400 {"answers": {"<key>": ["…"]}}` (unknown key, archived
question, inactive choice, too long, more than one key for `choice`).

## Privacy
No endpoint returns another account's data. Public endpoints are unchanged (FR-019).
