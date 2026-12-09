# Data model: Member profiles (Slice 019)

## `accounts.User` (exists) — three new fields
| Field | Type | Notes |
|---|---|---|
| `bio` | `CharField(160, blank)` | Shown on `/me` and the Learner page only |
| `phone_prompt_later_at` | `DateTimeField(null)` | Set once by Later (card or `/me/welcome`); never cleared (Later is final) |
| `details_note_dismissed_at` | `DateTimeField(null)` | "Add more about you" note dismissed |

`phone` stays `CharField(20, blank, e164_validator)`; input is normalised first (research R3).
`ask_phone` (derived, session) = `phone == "" and phone_prompt_later_at is None`.
`auditlog.register(User…)` already records changes to these fields (no exclusion needed).

## `profiles.ProfileQuestion` (new, ClusterableModel)
| Field | Type | Notes |
|---|---|---|
| `key` | `SlugField(64, unique)` | Stable; never shown; set on create, read-only after |
| `kind` | `text` · `choice` · `multi` · `subjects` | `subjects` = several choices from the site's Subjects |
| `label_en`, `label_hi` | `CharField(120)`, `CharField(120, blank)` | Hindi blank → English |
| `hint_en`, `hint_hi` | `CharField(200, blank)` | |
| `max_length` | `PositiveSmallIntegerField(default 120)` | `text` only, ≤ 300 |
| `shown_if` | `FK(ProfileChoice, null, SET_NULL)` | Show only when the member's answer holds this choice |
| `sort_order` | `IntegerField` | Orderable |
| `archived` | `BooleanField(False)` | Hidden from `/me`; kept in exports, Learner page, CSV |

## `profiles.ProfileChoice` (new, Orderable)
| Field | Type | Notes |
|---|---|---|
| `question` | `ParentalKey(ProfileQuestion, related_name="choices")` | |
| `key` | `SlugField(64)` | Unique per question; stable |
| `label_en`, `label_hi` | `CharField(80)`, `CharField(80, blank)` | |
| `archived` | `BooleanField(False)` | Not offered any more; existing answers still shown |

## `profiles.ProfileAnswer` (new)
| Field | Type | Notes |
|---|---|---|
| `user` | `FK(User, CASCADE)` | Deleted with the account (FR-021) |
| `question` | `FK(ProfileQuestion, PROTECT)` | Questions are archived, never deleted |
| `text` | `CharField(300, blank)` | `text` kind |
| `choices` | `ArrayField(CharField(64), default=list)` | `choice` (one), `multi`, `subjects` (Subject `translation_key`s) |
| `updated_at` | `DateTimeField(auto_now)` | |

Constraints and indexes: unique `(user, question)`; GIN on `choices`; index `(question, user)`.
Validation (service `profiles.services.save_answers`): unknown or archived question keys refused; a `choice` answer
holds exactly one active key; `multi`/`subjects` hold active keys only (subjects: existing Subject translation keys);
text trimmed, ≤ `max_length`; an empty value deletes the row.

## Starting data (migration `0002_starting_questions`, research R8)
`city` text · `state` choice (36 states and UTs + `outside-india`) · `i-am` choice (`student`, `parent`, `teacher`,
`professional`, `other`) · `class` choice, `shown_if = i-am/student` (`class-1` … `class-12`, `undergraduate`,
`postgraduate`, `competitive-exam`, `other`) · `school` text · `subjects` subjects · `want-to-learn` text (200) ·
`heard-from` choice (`friend-family`, `youtube`, `whatsapp`, `facebook-instagram`, `google`, `shreeji-tutorials`,
`other`). All with English and Hindi wording.

## Data export (format version 4 → 5)
`profile` gains `bio`; new section `profile_details`: `[{question, question_key, archived, answer}]` with the
answer's words in English; `prompts`: `{phone_later_at, details_note_dismissed_at}`.
