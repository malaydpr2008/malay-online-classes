# Research: Member profiles (Slice 019)

Decisions taken while planning, from the code as it is on `main` (2026-12-09).

## R1 · The welcome card follows the staff-links pattern (018b R2)
- **Decision:** `components/shell/PhoneCard.tsx`, server HTML rendered once in `SiteShell`, `hidden`, holding no
  personal data. The shell script (`enhance-script.ts`) reveals it when `window.mocSession` resolves to a user with
  `ask_phone: true` and the path is not `/auth/*` or `/me/welcome`. **Add** is a plain link to
  `/me/welcome?next=<current path>`; **Later** is a button whose handler POSTs `/api/v1/me/prompts/` with the shell's
  existing `csrfToken()` and hides the card. Fixed position at the bottom (above the phone tab bar, like the Edit
  pill, `start-4 end-4` on phones, a 24 rem card on desktop), so revealing it moves nothing (CLS). Polite live region,
  focusable buttons, no focus trap. Messages in a server-only namespace `welcome` (not in `LocaleDocument`'s client
  list).
- **Rationale:** sign-up's `finish()` (`components/auth/forms.tsx`) must not change (D7, FR-001), and public pages are
  ISR (ADR-0010): only the shell script can show a per-person card without a client provider or a JS-budget cost.
  The 018b pill proved the pattern and its hydration rules (`suppressHydrationWarning`, a non-`template` wrapper).
- **Alternatives:** a redirect to `/me/welcome` after sign-up (changes the sign-up flow: refused by D7); a client
  island in the shell (JS budget, constitution V); asking on `/me` only (most members never open `/me`).

## R2 · `ask_phone` is one field on the session answer
- **Decision:** `GET /api/v1/me/session/` adds `user.ask_phone = not user.phone and user.phone_prompt_later_at is
  None`. Every account without a phone gets it, old or new (clarification 2026-12-09).
- **Rationale:** the shell already makes exactly one session request per page (`window.mocSession`, 005 R2); one
  boolean costs nothing and keeps the rule in the backend (constitution I).

## R3 · Phone input is normalised in the backend, no new dependency
- **Decision:** `accounts/phones.py` `normalize(raw) -> str`: strip spaces, dashes, dots, brackets; `+…` stays as
  typed; 10 digits starting 6–9 → `+91…`; `0` + 10 digits → `+91…`; `91` + 10 digits → `+91…`; then the existing
  `e164_validator`. `MeUpdateSerializer.validate_phone` calls it, so the existing `/me` form gains the same leniency
  (a superset of what it accepts today). Empty stays empty (the phone is optional, FR-007).
- **Rationale:** India is nearly all our members; other countries type `+` and their code. `phonenumbers` (8 MB of
  metadata, a new dependency) would add per-country validity checks we don't need before Telegram verification
  (slice 020), constitution VIII.
- **Alternatives:** `phonenumbers` / `django-phonenumber-field`; a country picker in the form (client JS, more taps).

## R4 · Profile questions live in a new app `profiles`, not in `accounts`
- **Decision:** `apps/api/profiles/` with `ProfileQuestion` (ClusterableModel), `ProfileChoice` (ParentalKey,
  orderable), `ProfileAnswer`. `User` gains only account facts: `bio`, `phone_prompt_later_at`,
  `details_note_dismissed_at` (migration in `accounts`). The app has its own `privacy.export_section` (the `qa`
  pattern) and `selectors` for the workspace filters.
- **Rationale:** `accounts` is the auth core; questions are content the owner edits. Slices 020–022 filter on
  answers, so one module owns their reads.

## R5 · Wording in two fields, not wagtail-localize
- **Decision:** `label_en`, `label_hi`, `hint_en`, `hint_hi` on questions; `label_en`, `label_hi` on choices; the API
  returns the reader's language with English standing in for a blank Hindi (FR-013).
- **Rationale:** a handful of short strings an Admin edits on one form; wagtail-localize's translation workflow is for
  pages and would split one question into two rows. The two-way rule of ADR-0017 is kept by the fallback.

## R6 · Answers: one row per member and question, choices as an array of keys
- **Decision:** `ProfileAnswer(user FK CASCADE, question FK PROTECT, text CharField(300), choices
  ArrayField(CharField(64)), updated_at)`, unique `(user, question)`, GIN index on `choices`. Choice answers store
  `ProfileChoice.key`; the Subjects question stores the Subject's `translation_key` (string), so Hindi and English
  Subjects are one choice. Clearing an answer deletes the row (FR-010).
- **Rationale:** filters become `Exists(ProfileAnswer … choices__contains=[key])`, one indexed subquery per filter;
  renaming a choice never touches answers (FR-018).
- **Alternatives:** JSON value (harder to index and validate); an M2M per choice (three tables for three kinds).

## R7 · "Shown only when" is one optional choice
- **Decision:** `ProfileQuestion.shown_if = FK(ProfileChoice, null)`. The API sends it as `{question, choice}` keys;
  the `/me` section hides the question while the condition is false; filters and the CSV ignore hidden answers
  (FR-011): the selector checks the condition in the same query.
- **Rationale:** the one rule needed (class/exam for Students); YAGNI on a rule language.

## R8 · Starting questions arrive by data migration
- **Decision:** `profiles/migrations/0002_starting_questions.py` creates the FR-012 questions and choices (en/hi) and
  grants the model permissions to the Admin role group. Re-running is a no-op (by key).
- **Rationale:** production gets them on deploy without `setup_site`; later changes are the owner's, in the workspace.

## R9 · Admins edit questions in Settings, with Wagtail's own log
- **Decision:** a Wagtail `ModelViewSet` "Profile questions" (inline choices, search by label, order field, archived
  filter) placed in the **Settings** menu (`menu.py` already groups Settings; the item is named there so
  `test_every_item_is_grouped` passes). Permissions: `profiles.add/change_profilequestion` granted to Admin only
  (Super Admin has all). Every save is a `ModelLogEntry` (Wagtail) and an `auditlog` entry (`apps.py`), as for
  other staff data. No delete: archive (answers keep a PROTECT reference).

## R10 · Learners report: filters are GET parameters, CSV like Course analytics
- **Decision:** `workspace.learners.search(query, role, phone, answers)` where `answers` is a list of
  `(question_key, value)` from `?q_<key>=<choice>|given|missing|text`; `profiles.selectors.matching(…)` builds the
  `Exists` subqueries. The template renders one select per choice question and a given/missing select per text
  question (plus a "contains" box), all inside the existing GET form. `?export=csv` streams the filtered rows
  (Course analytics pattern, `report_exported` audit with the filter string). Learner page reads
  `profiles.selectors.answers_of(user)`.
- **Performance:** answer filters are indexed `Exists`; the page and CSV read answers for the page's users in one
  query; target < 1 s for 10,000 accounts (SC-005), measured by `just workspace-load --volume`.

## R11 · New endpoints and the guards
- `GET/PUT /api/v1/me/profile/`, `POST /api/v1/me/prompts/`, the session field and `bio` on `PATCH /me/`. All are
  member-only (except session); they go into `NOT_CONTENT` in `core/tests/test_no_lost_content.py`. The shell's new
  path is checked against the schema by `tests/unit/enhance-script.test.ts` (constitution I exception a).
- Throttle: the existing `AccountWriteThrottle` on PUT/POST.

## R12 · Tests that keep sign-up untouched
- The existing auth E2E specs and `accounts` tests are not edited (SC-003: the diff of those files is empty, checked
  at wrap-up). New E2E `e2e/profile.spec.ts`: sign up with the existing helper, see the card on the page you came
  from, Add → save → back, Later on another account, an empty-profile account and a visitor open a course, a lesson,
  an article, an Answer and `/donate` with no prompt in the content (SC-002), en and hi.
