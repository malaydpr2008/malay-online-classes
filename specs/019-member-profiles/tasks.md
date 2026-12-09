# Tasks: Member profiles (Slice 019)

**Input**: Design documents from `specs/019-member-profiles/` (spec, plan, research R1–R12, data-model,
contracts/me-profile.md, contracts/workspace.md, quickstart)
**Tests**: required (constitution III; phone, answers, privacy and filters are domain rules: tests first).

**Order:** foundation, then US1 (P1, MVP), US2, US5 (privacy across everything US1–US2 added), US3, US4, polish.
Commit after each story: `feat: … (019 USx)`; `just verify --fast` per story (`MYPY_CACHE_DIR=/tmp/mypy-cache` in
the dev VM), `just verify` after stories with E2E. **Never edit** the existing auth specs and tests
(`apps/web/e2e/auth*.spec.ts`, `apps/api/accounts/tests/test_auth*.py`, `test_signup*.py`): SC-003.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [x] T001 Create `specs/019-member-profiles/validation.md` (format of `specs/018c-workspace-comfort/validation.md`) with sections CI, Budgets, Load (SC-005), Sign-up untouched (SC-003), Owner content edits (Privacy Policy sentence)
- [x] T002 Set the slice status to 🟦 in `docs/08-slice-roadmap.md` (table row 019)

## Phase 2: Foundational (blocks every story)

- [x] T003 `apps/api/accounts/models.py`: `User.bio` (`CharField(160, blank=True)`), `phone_prompt_later_at`, `details_note_dismissed_at` (`DateTimeField(null=True, blank=True)`); `just makemigrations` → `accounts/migrations/00xx_profile_fields.py`; admin "Profile" fieldset shows `bio` (read-only timestamps)
- [x] T004 Create app `apps/api/profiles/` (`apps.py`, empty `models.py`, `tests/__init__.py`), add to `INSTALLED_APPS` after `accounts`; add `just seed-profiles` recipe stub (`manage.py seed_profiles`, refuses production via `core.seeding.refuse_in_production`)

---

## Phase 3: User Story 1 · A new member adds their phone in one step (P1) 🎯 MVP

**Goal**: welcome card → `/me/welcome` → phone saved; Later is final; sign-up untouched (R1–R3).
**Independent test**: sign up from a course page, see the card, add `098765 43210`, land back, `/me` shows `+919876543210`; another account presses Later: no card anywhere, reminder on `/me`.

### Tests (write first)
- [x] T005 [P] [US1] `apps/api/accounts/tests/test_phones.py`: table of inputs → E.164 (`9876543210`, `098765 43210`, `+91 98765-43210`, `91 9876543210`, `(+44) 20 7946 0958` → `+442079460958`, `+1 415 555 0100`) and refusals (`12345`, `5876543210`, `abc`, `+0123`); empty stays empty
- [x] T006 [P] [US1] `apps/api/accounts/tests/test_session_ask_phone.py`: visitor `user: null`; no phone + no Later → `ask_phone: true`; phone → false; Later → false; old account (created before, no phone) → true; `PATCH me/` with `098765 43210` stores `+919876543210`; invalid phone → 400 unchanged shape — *as `accounts/tests/test_welcome_prompts.py` + `test_session.py`*
- [x] T007 [P] [US1] `apps/api/accounts/tests/test_prompts.py`: `POST me/prompts/` `phone_later` sets the time once (second call keeps the first), `details_note` likewise, unknown → 400, anonymous → 403, CSRF enforced, throttle class present; `GET me/` exposes `phone_prompt_later`, `details_note_dismissed`, `bio` — *in `accounts/tests/test_welcome_prompts.py`*
- [x] T008 [P] [US1] `apps/web/tests/unit/enhance-script.test.ts` (extend): card revealed when session user has `ask_phone`, not for visitors, not on `/auth/*` or `/me/welcome` (en and `/hi/`); Add link carries `next` = current path; Later POSTs `/api/v1/me/prompts/` with `X-CSRFToken` and hides the card; the path exists in the OpenAPI schema (existing path check) — *as `tests/unit/phone-card.test.ts`*

### Implementation
- [x] T009 [US1] `apps/api/accounts/phones.py` `normalize()` (R3); `MeUpdateSerializer.validate_phone` uses it; add `bio` to `MeUpdateSerializer` and `bio`, `phone_prompt_later`, `details_note_dismissed` to `MeSerializer`
- [x] T010 [US1] `apps/api/accounts/views.py`: `SessionUserSerializer.ask_phone` + payload; `PromptView` (`POST`, `AccountWriteThrottle`, `extend_schema` operation `me_prompts_create`); `accounts/urls.py` `prompts/` (name `me-prompts`); add `me-prompts` to `NOT_CONTENT` in `apps/api/core/tests/test_no_lost_content.py`
- [x] T011 [US1] `just gen-client`; `apps/web/src/lib/me.ts`: `laterPhone()`, `dismissDetailsNote()`, `bio` in `updateMe`
- [x] T012 [P] [US1] `apps/web/src/components/shell/PhoneCard.tsx` (server, StaffLinks pattern: hidden wrapper `data-phone-card`, `role="status"`/`aria-live="polite"`, Add `<a data-phone-add>` to `/me/welcome`, Later `<button data-phone-later>`, fixed bottom above the tab bar, full width on phones / 24 rem at `md`); render in `SiteShell.tsx`; server-only messages `welcome.card.*` in `messages/en.json`, `hi.json` — *built, then changed by the owner (2026-12-09): an in-flow banner under the header, not a fixed card (CI showed the card covering a lesson's button)*
- [x] T013 [US1] `apps/web/src/components/shell/enhance-script.ts`: `phoneCard()` handler run after the session resolves (`ask_phone`), path exclusions, sets Add `href` with `?next=` (locale-aware prefix from `<html lang>`), Later → POST then `hidden = true`; while shown, add `data-phone-card-open` on `<html>` and one CSS rule in `globals.css` lifts the Edit pill above the card — *the `data-phone-card-open` flag and its CSS were removed with the banner change*
- [x] T014 [US1] `apps/web/src/app/[locale]/(site)/me/welcome/page.tsx` + `components/account/PhoneWelcome.tsx` (client, `AuthMessages` + `AccountShell`, kit `Field`/`Input`/`Button`): one phone field (`inputMode="tel"`, `autoComplete="tel"`, hint), Save → `updateMe({phone})` → `safeNext(next, "/me")`; Later → `laterPhone()` → same; shows the current number when one exists; `robots: noindex`; strings `me.welcome.*` en/hi
- [x] T015 [US1] `components/account/ProfileForm.tsx`: quiet "Add your phone number" reminder next to the phone field while it is empty
- [x] T016 [US1] `apps/web/e2e/profile.spec.ts` (new; `test`/`expect` from `e2e/helpers/test.ts`): sign up (existing helper) from a course page → back on it → card → Add → `098765 43210` → Save → back, `/me` shows `+919876543210`, no card on reload; second account Later → no card on two other pages, reminder on `/me`; seeded old account without phone sees the card; visitor sees no card; the steps from landing to saved take under 30 s (SC-001, measured in the test)
- [x] T017 [US1] T005–T008 + T016 green; `just verify` (E2E); confirm `git diff main --stat -- apps/web/e2e/auth* apps/api/accounts/tests/test_auth* apps/api/accounts/tests/test_signup*` is empty; commit `feat: ask for the phone once signed up (019 US1)`

---

## Phase 4: User Story 2 · A member tells us a little more (P2)

**Goal**: owner-editable optional questions + bio on `/me` (R4–R8).
**Independent test**: answer three questions and the bio, reload, clear one; Student shows the class question; Hindi wording on `/hi/me`; an empty profile reaches every page.

### Tests (write first)
- [x] T018 [P] [US2] `apps/api/profiles/tests/test_models.py`: unique `(user, question)`; choice key unique per question; PROTECT on question delete; starting data migration creates the FR-012 keys with en/hi wording and is a no-op when re-run — *in `profiles/tests/test_api.py` (models and starting data)*
- [x] T019 [P] [US2] `apps/api/profiles/tests/test_api.py`: `GET me/profile/` order, kinds, labels in en and hi, blank Hindi → English, archived questions/choices absent, `shown_if` shape, subjects choices from live Subjects (one per `translation_key`); `PUT` partial update, clear with `null`/`""`/`[]`, refusals (unknown key, archived question, inactive choice, two keys for `choice`, text over `max_length`, unknown subject), anonymous 403; query count bounded (questions+choices one query, answers one)

### Implementation
- [x] T020 [US2] `apps/api/profiles/models.py`: `ProfileQuestion` (ClusterableModel), `ProfileChoice` (Orderable, ParentalKey), `ProfileAnswer` (ArrayField + GIN, index `(question, user)`) per data-model.md; `migrations/0001_initial.py`; `0002_starting_questions.py` (FR-012 en/hi; `class.shown_if = i-am/student`)
- [x] T021 [US2] `apps/api/profiles/selectors.py` (`questions_for(language)`, `answers_of(user, include_archived=False)`, `visible(answers)` applying `shown_if`) and `services.py` (`save_answers(user, data)` with the validation in data-model.md, one transaction)
- [x] T022 [US2] `apps/api/profiles/api.py` (serializers + `ProfileView` GET/PUT, `AccountWriteThrottle` on PUT, `extend_schema`), route `me/profile/` (name `me-profile`) via `accounts/urls.py` include; `me-profile` in `NOT_CONTENT`; `just gen-client`; `lib/me.ts` `getProfile()`, `saveProfile()`
- [x] T023 [US2] `apps/web/src/components/account/ProfileDetails.tsx` (client, route-local, kit only): "More about you" with each kind (text input, radio group for `choice`, checkboxes for `multi`/`subjects`), `shown_if` hiding, bio textarea with counter (≤ 160, via `updateMe`), Save per section with saved/error states, dismissible "Add more about you" note (`dismissDetailsNote()`); "Member since" (`date_joined`, `Asia/Kolkata`, locale date) in `ProfileForm.tsx`; render under `ProfileForm` on `me/page.tsx`; strings `me.details.*` en/hi — *single-choice questions use a select (37 states; a radio group can't be cleared); one Save for answers and bio*
- [x] T024 [US2] `apps/api/profiles/management/commands/seed_profiles.py`: 40 members (5 without phone) with varied answers, `--volume N` generated members (bulk), idempotent by email prefix `member-`
- [x] T025 [US2] E2E in `e2e/profile.spec.ts`: answer I am a = Student → class shows → pick Class 10, city, bio → Save → reload kept; clear city; `/hi/me` Hindi labels; empty-profile member and visitor open home, a course, a lesson, an article, an Answer and `/donate`: main content visible, URL unchanged (SC-002)
- [x] T026 [US2] T018–T019 + T025 green; `just verify`; commit `feat: optional profile details on /me (019 US2)`

---

## Phase 5: User Story 5 · Members' data stays theirs (P1, after US1–US2 so it covers all new data)

**Goal**: no leaks; export v5; deletion (FR-019–022).
**Independent test**: member B can't read A's data anywhere; A's export holds phone, bio, answers, prompts; deletion removes answers.

- [x] T027 [P] [US5] `apps/api/profiles/tests/test_privacy.py`: seed A with phone, bio, answers; as B (and as a visitor) GET every resolvable `/api/v1/` URL from the URL walk used by `test_no_lost_content.py` (with sample ids) and assert A's phone, email, bio and answer texts appear nowhere; comment and Q&A names still short names
- [x] T028 [P] [US5] `apps/api/accounts/tests/test_export_v5.py`: `format_version == 5`, `profile.bio`, `profile_details` (archived included, English words), `prompts`; deletion after the grace period leaves no `ProfileAnswer` rows
- [x] T029 [US5] `apps/api/profiles/privacy.py` `export_section(user)`; `accounts/privacy.py` bumps to 5 and adds `bio`, `profile_details`, `prompts`; deletion relies on CASCADE (assert in T028)
- [x] T030 [US5] T027–T028 green; `just verify --fast`; commit `feat: profile data in export and deletion, privacy guard (019 US5)`

---

## Phase 6: User Story 3 · Admins see who joined, filter and export (P2)

**Goal**: Learners report filters, Learner page profile, CSV (R10, contracts/workspace.md).
**Independent test**: "Student, Class 10, Rajasthan, phone given" lists exactly the seeded matches; CSV same rows; audit shows the download; Reviewer refused.

### Tests (write first)
- [x] T031 [P] [US3] `apps/api/workspace/tests/test_learners_profiles.py`: each parameter alone and combined; hidden answers count as missing (class without Student); archived questions not offered; count shown; Learner page shows phone, bio, answers (archived marked), still no progress; CSV header and rows match the list, English words, `; `-joined; `report_exported` audit with the filter string; `learner_viewed` unchanged; Reviewer/Editor/Writer refused on list, page and CSV; query count for a page of 50 bounded

### Implementation
- [x] T032 [US3] `apps/api/profiles/selectors.py` `matching(users, filters)` (indexed `Exists`, `shown_if` aware) and `answers_for(users)` (one query); `apps/api/workspace/learners.py` `search(query, role, phone, answers)`
- [x] T033 [US3] `apps/api/workspace/views.py` `LearnersView`: parse `phone`, `a_*`, `t_*`; context with filter controls built from active questions; `?export=csv` (Course analytics pattern, streaming for large lists); `LearnerView` adds the profile; templates under `workspace/templates/workspace/` (selects in the existing GET form, phone and profile columns)
- [ ] T034 [US3] Load: extend `seed_profiles --volume` to answer for the 10,000 `seed-workspace --volume` Learners; time Learners with three answer filters via `just workspace-load`; record in validation.md (< 1 s, SC-005) — *owed: load timing needs a running stack (dev VM `just workspace-load`); not run (first PC, no local runs)*
- [x] T035 [US3] `apps/web/e2e/workspace-profiles.spec.ts` (admin 2FA helper as in 015/018c specs): filter Student + Class 10 + Rajasthan → expected names; Download CSV → file has those rows
- [x] T036 [US3] T031 + T035 green; `just verify`; commit `feat: profile filters and CSV in Reports → Learners (019 US3)`

---

## Phase 7: User Story 4 · Admins keep the questions up to date (P3)

**Goal**: Settings → Profile questions (R9).
**Independent test**: add "Board" with Hindi wording → on `/me` in both languages → answer → filter by it; archive → gone from `/me`, kept in export.

- [x] T037 [P] [US4] `apps/api/profiles/tests/test_admin.py`: Admin can list/add/edit/reorder/archive; non-Admin staff refused; `key` and `kind` read-only after create; no delete action; each save writes a `ModelLogEntry` and an auditlog entry; renaming a choice changes the shown words of old answers, not the stored key; archiving keeps answers in export and Learner page
- [x] T038 [US4] `apps/api/profiles/admin_views.py` `ProfileQuestionViewSet` (`ModelViewSet`, InlinePanel choices, `search_fields` on labels with `search_backend_name = None`, archived filter, `sort_order`), `wagtail_hooks.py` registers it in the Settings menu (`register_settings_menu_item` / viewset menu in `settings`); `apps.py` `auditlog.register(ProfileQuestion)`, `ProfileChoice`; migration `0003_admin_permissions.py` grants add/change/view to the Admin group only; check `workspace/menu.py` grouping test passes — *a `SnippetViewSet` in the Settings menu; permissions granted in `0002_starting_questions` (no 0003); deletion refused by a permission policy*
- [x] T039 [US4] E2E in `e2e/workspace-profiles.spec.ts`: add "Board" (CBSE/RBSE/Other) with Hindi → `/me` and `/hi/me` show it → answer → Learners filter by it
- [x] T040 [US4] T037 + T039 green; `just verify`; commit `feat: Admins edit profile questions in Settings (019 US4)`

---

## Phase 8: Polish & wrap-up

- [x] T041 [P] `CLAUDE.md`: a "Member profiles (slice 019)" section (where rules live: `accounts.phones`, `ask_phone`, `profiles.selectors/services`, PhoneCard + shell handler, `seed-profiles`, privacy test)
- [x] T042 [P] `docs/10-profile-and-telegram.md` §2–§4, §7 and `docs/03-domain-model.md`: "planned" → built where done; `docs/04-roles-permissions.md`: Profile questions (Admin)
- [ ] T043 `/ui-review /me` and `/me/welcome` (en/hi, light/dark, phone and desktop); axe via `e2e/ui-a11y.spec.ts` routes (add `/me/welcome`) — *partly: `/me/welcome` added to `e2e/helpers/routes.ts`, axe green in CI en/hi × light/dark; `/ui-review` screenshots owed in the dev VM*
- [x] T044 validation.md: CI results, budgets from CI Lighthouse (`full-ci` label), load timing, SC-003 empty diff, the owner's Privacy Policy sentence (content edit, not code)
- [x] T045 `/slice-wrapup`

## Dependencies

Setup → Foundational (T003–T004) → US1 → US2 → US5 → US3 → US4 → Polish. US3 needs US2's models; US4 needs US2's
models and benefits from US3's filters (its E2E uses them). Within a story, tests before implementation.

## Parallel examples

- US1: T005, T006, T007, T008 together; then T012 alongside T009–T011.
- US2: T018 and T019 together.
- US5: T027 and T028 together.
- Polish: T041, T042 together.

## Implementation strategy

MVP = Foundational + US1: the owner's one request (phones) can ship alone (the launch option in `docs/08`). Each
later story is its own commit and demo; stop and ship at any story boundary if needed.
