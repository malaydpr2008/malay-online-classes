# Tasks: Vidya Setu becomes Shreeji Tutorials (Slice 026c)

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md),
[contracts/addresses.md](contracts/addresses.md), [contracts/api.md](contracts/api.md), [quickstart.md](quickstart.md)

**Tests**: requested by the spec's acceptance (guards, redirect table, namespace, E2E walks); written before the code they
prove (marked "first").

**Order**: Setup → Foundational → US1 (name) → US3 (old links) → US5 (nothing breaks) → US2 (door) → US4 (namespace) →
Polish. Commit per story: `feat: … (026c USx)`; `just verify --fast` after each, `just verify` where E2E changed.

## Phase 1: Setup

- [X] T001 Read `bash scripts/slice-brief.sh 026c`, `contracts/addresses.md`, and grep the current call sites to confirm the
  inventory in plan.md (`grep -rn "/setu\|/institutes/\|vidya-setu" apps/api apps/web/src apps/web/e2e`); note any site
  not in plan.md in `specs/026c-shreeji-tutorials/research.md` § R3

## Phase 2: Foundational (blocks US2–US5)

- [X] T002 [P] Test first: `apps/api/setu/tests/test_addresses.py` — every helper of contracts/addresses.md § "Links the
  system makes" with and without language (`site_url` adds `/hi`), `public(slug)` = `/institute` for the brand centre and
  `/institute/{slug}` otherwise, `RESERVED` equals the contract's list
- [X] T003 [P] Test first: `apps/web/tests/unit/setu-paths.test.ts` — the same pairs for `setu-paths.ts`
- [X] T004 Create `apps/api/setu/addresses.py`: `work(slug, part="")`, `public(institute)`, `register()`, `join(code="")`,
  `invite(token)`, `apply(slug="")`, `my(id)`, `for_institutes()`, `RESERVED = frozenset({"gallery","work","apply","invite",
  "join","my","for-institutes","register","events","news","centres"})`, `name_taken(slug)` (reserved word or an
  institute's slug); paths only, `telegram.texts.site_url` adds host and language
- [X] T005 [P] Create `apps/web/src/lib/setu-paths.ts` (named so because `src/lib/setu.ts` already exists) with the same helpers (path strings for `Link` from
  `@/i18n/navigation`, which adds the locale)

## Phase 3: US1 · One name everywhere (P1)

**Goal**: "Shreeji Tutorials" (Latin letters, both languages) wherever "Vidya Setu" was. **Independent test**: guards pass;
menus, staff menu, bot texts read the new name in en and hi.

- [X] T006 [P] [US1] Test first: `apps/web/tests/unit/no-old-name.test.ts` — refuse the phrases `Vidya Setu` and
  `विद्या सेतु` (exact, case-insensitive for Latin) in `messages/en.json` and `messages/hi.json`, and a plain-text
  search of every file under `src/` (comments that name the old name as history must say "formerly Vidya Setu" and are
  allowed only in that exact form); `विद्यार्थी` must pass
- [X] T007 [P] [US1] Test first: `apps/api/setu/tests/test_old_name.py` — same phrases refused in `telegram/texts.py` values,
  every file under `setu/templates/`, `accounts/templates/` emails that mention institutes, and the labels from
  `setu/wagtail_hooks.py` and `setu/workspace_views.py` (rendered menu label and page titles)
- [X] T008 [US1] `apps/web/messages/en.json` and `hi.json`: rename `common.vidyaSetu` → `common.shreejiTutorials`
  ("Shreeji Tutorials" in both files); rewrite the 11 other keys per FR-002 (`title`s, `cardOpen`, `already_sent`, `more`,
  `back`, `whatsappText` "{institute} invites you to work with it on Shreeji Tutorials…", the for-institutes page `title`,
  `description`, `eyebrow` "Shreeji Tutorials · for institutes", `soon`); Hindi sentences rewritten with the Latin name,
  intros ≤ 120 letters (`short-intros.test.ts`); run `just i18n-check`
- [X] T009 [US1] Update every user of `common.vidyaSetu` (`src/components/shell/MenuSheet.tsx`, `AccountMenu.tsx`, account
  card, setu components) to `common.shreejiTutorials`
- [X] T010 [P] [US1] `apps/api/telegram/texts.py`: code, new-institute (subject and body), welcome, paused texts in en and hi
  ("{code} is your code for Shreeji Tutorials…", "New institute wants to join Shreeji Tutorials: {name}", "Welcome to
  Shreeji Tutorials! …", "{name} is paused in Shreeji Tutorials…"); if a consent text changes raise `CONSENT_VERSION`
  (expected: none changes)
- [X] T011 [P] [US1] `apps/api/setu/wagtail_hooks.py` (menu label "Shreeji Tutorials", keep `name="vidya-setu"` as the
  internal menu key and `workspace/menu.py` placement), `apps/api/setu/workspace_views.py` titles,
  `apps/api/setu/templates/setu/institute.html`, `institutes.html`: visible "Vidya Setu" → "Shreeji Tutorials"
- [X] T012 [US1] Run the guards green; `cd apps/api && uv run pytest setu telegram`; `pnpm --filter web test`; commit
  `feat: Vidya Setu is now Shreeji Tutorials in every text (026c US1)`

## Phase 4: US3 · Old links keep working (P1)

**Goal**: new addresses served, every old one 308 once. **Independent test**: redirect table test + `curl -sIL` per pattern.

- [X] T013 [P] [US3] Test first: `apps/web/tests/unit/setu-redirect.test.ts` — `setuTarget(pathname, centreSlug)` over every
  row of contracts/addresses.md § Old addresses × {en, `/hi`} × {no query, query} × {trailing slash}; non-matching paths
  (`/setup`, `/setu-x`, `/institute/work`) return null
- [X] T014 [US3] Create `apps/web/src/lib/setu-redirect.ts`: pure `setuTarget()` plus `centreSlug()` (cached 60 s fetch of
  `GET /api/v1/setu/centre/`, last value or null on error, as `masterclass-redirect.ts`); fetch only for `/institutes/*`
- [X] T015 [US3] `apps/web/src/proxy.ts`: before i18n routing, `setuTarget` → `NextResponse.redirect(new URL(target +
  search, request.url), 308)`
- [X] T016 [US3] Move routes with `git mv` (history kept): `app/[locale]/(site)/setu/[slug]/**` →
  `institute/work/[slug]/**`; `setu/page.tsx` → `institute/work/page.tsx`; `setu/{apply,invite,join,my}/**` →
  `institute/{apply,invite,join,my}/**`; `vidya-setu/page.tsx` → `institute/for-institutes/page.tsx` (keep `noindex: true`)
- [X] T017 [US3] Extract the CMS page drawing of `app/[locale]/(site)/[[...slug]]/page.tsx` (metadata + view + JSON-LD +
  WhatsApp + EditMark) into `src/components/cms/CmsRoute.tsx` (server) used by the catch-all; filter `/institute/*` out of the
  catch-all's `generateStaticParams` (research R2)
- [X] T018 [US3] Move `institutes/[slug]/page.tsx` → `institute/[slug]/page.tsx` resolving in order: centre slug →
  `permanentRedirect("/institute")`; CMS page at `/institute/{slug}` → `CmsRoute`; institute public page (as before,
  `noindex`); `resolveRedirect` → `notFound()`; `generateStaticParams` = CMS children of `/institute`
- [X] T019 [US3] Replace every hand-written service path in `apps/web/src/components/setu/*.tsx`, `shell/AccountMenu.tsx`,
  `shell/MenuSheet.tsx` (menu now opens `paths.work()`) and route files with the new addresses (`setu-paths.ts` helpers where a path is built; literal `/institute/…` strings in components, guarded by `setu-paths.test.ts`) (keep `prefetch={false}` on
  shell links)
- [X] T020 [US3] Replace server-built links with `setu/addresses.py`: `setu/api.py` invite link, `setu/notify.py` (all
  eight), `setu/pdf.py` slip QR and printed address (`join()`), `setu/workspace_views.py` page address (`public()`); update
  the PDF pictures only if the printed address changed (`setu/tests/pictures/*-now.png` → keep as `<name>.png` after a look)
- [X] T021 [P] [US3] Source guard: `apps/web/tests/unit/setu-paths.test.ts` (extend) and `apps/api/setu/tests/test_addresses.py`
  (extend) refuse `"/setu` and `/institutes/` literals in `apps/web/src` and `apps/api/setu` outside `setu-redirect.ts` and
  migrations
- [X] T022 [P] [US3] `apps/web/src/app/robots.ts`: PRIVATE adds `/institute/work`, `/institute/apply`, `/institute/invite`,
  `/institute/join`, `/institute/my` (keep `/setu`)
- [X] T023 [US3] `next build` (CI-like) passes with no route conflict; `/institute/gallery` still draws the gallery and
  `/institute/gallery/anything` answers 404 (FR-013; assert both in `institute-door.spec.ts`, T036)
- [X] T024 [US3] Commit `feat: the institute service lives under /institute, old addresses redirect (026c US3)`

## Phase 5: US5 · Nothing breaks inside (P1)

**Goal**: 024–026a behaviour unchanged at new addresses. **Independent test**: their E2E and `test_apart.py` pass.

- [X] T025 [US5] `apps/web/e2e/setu.spec.ts` and helpers: addresses under `/institute`, entry from the renamed menu item
  ("Shreeji Tutorials"), `accessible()` 360 px checks on every moved route; the 026a "≤ 3 taps to attendance" walk starts from the renamed
  menu item (SC-003); `e2e/helpers/routes.ts` ui-shots/axe routes
  updated to the new addresses
- [X] T026 [US5] `cd apps/api && uv run pytest setu/tests/test_apart.py setu/tests/test_source.py` (API paths unchanged:
  must pass untouched); fix only call sites, never the walls; `/check` tests of 026 pass untouched (FR-017)
- [ ] T027 [US5] `just verify` (E2E at `--workers=2`); commit `test: 024–026a walks start from Shreeji Tutorials (026c US5)`

## Phase 6: US2 · The Shreeji Tutorials page is the door (P1)

**Goal**: `/institute` shows Register · I have a joining slip · My Shreeji Tutorials; the centre's form at
`/institute/register`. **Independent test**: E2E at 360 px, en/hi, signed out/in.

- [X] T028 [P] [US2] Test first: `apps/api/setu/tests/test_centre.py` — mark/clear via services and command; "At most one
  row has `true`" (second mark moves it, constraint holds under a race: IntegrityError path); `Record` rows
  `brand_centre_set`/`brand_centre_cleared`; `GET /api/v1/setu/centre/` 200 `{slug, name, registration_open}` and 404 for none,
  not approved, paused; cache cleared on mark/clear
- [X] T029 [US2] `apps/api/setu/models/institutes.py`: `brand_centre = models.BooleanField(default=False)` with
  `UniqueConstraint(fields=["brand_centre"], condition=Q(brand_centre=True), name="setu_one_brand_centre")`; `Record.Action`
  gains `brand_centre_set`, `brand_centre_cleared`; `just makemigrations` → `setu/migrations/0007_brand_centre.py`
- [X] T030 [US2] `apps/api/setu/services.py`: `mark_brand_centre(institute, owner)` (locked, clears any other in the same
  transaction) and `clear_brand_centre(owner)`; `apps/api/setu/management/commands/setu_brand_centre.py` (`<slug>` |
  `--clear`, refuses in nothing else but missing slug)
- [X] T031 [US2] `GET /api/v1/setu/centre/` in `apps/api/setu/api_pages.py` + `setu/urls.py` (`setu-centre`), cached with the
  025 public page's tag; register in `core/public_reads.py` `NOT_CONTENT`; `just gen-client`
- [X] T032 [US2] Staff switch "Shreeji Tutorials' own centre" on the institute's staff page in
  `apps/api/setu/workspace_views.py` + template (`setu.run_setu`, POST, CSRF), labels en/hi in the heads' records page
  (`messages` `setu.records.*` for the two actions)
- [X] T033 [US2] `apps/web/src/app/[locale]/(site)/institute/register/page.tsx`: the centre's registration form (the 025 form
  component of the public page, without the page body), `noindex`; 404 when `GET /setu/centre/` is 404 or
  `registration_open` is false
- [X] T034 [US2] `apps/web/src/components/institute/InstituteDoor.tsx` (server, kit `Card` + `buttonClasses`, `Link` with
  `prefetch={false}`): Register (only when the centre answers `registration_open`), "I have a joining slip"
  (`paths.join()`), "My Shreeji Tutorials" (`paths.work()`); messages namespace `institute.door` in en and hi (server-only,
  not added to `LocaleDocument` client namespaces); drawn by `CmsRoute` only for page type `institute`, after the first
  body block
- [X] T035 [US2] `apps/web/src/components/setu/SetuHome.tsx` (now `/institute/work`): empty state for a person with nothing
  points to Register (when open) and the slip page; titles read "My Shreeji Tutorials"
- [X] T036 [US2] E2E `apps/web/e2e/institute-door.spec.ts`: at 360 px in en and hi, signed out and signed in, each entry in ≤ 2
  taps from `/institute`; Register hidden with no centre; five old URLs and an old slip QR (`/setu/join/{code}`) each land
  in one hop; axe on `/institute`, `/institute/register`, `/institute/work`
- [ ] T037 [US2] `just verify`; commit `feat: the Shreeji Tutorials page is the door (026c US2)`

## Phase 7: US4 · One set of names under /institute (P2)

**Goal**: reserved words, institute slugs and page slugs never collide. **Independent test**: each kind refused with a
message in both languages; `setu_check_names` reports.

- [X] T038 [P] [US4] Test first: `apps/api/setu/tests/test_names.py` — apply with name "Work"/"Gallery" gets a non-reserved
  slug; (no `name_reserved` answer: slugs are chosen, rename keeps the address, see contracts/api.md); `InstitutePage` child form refuses `work`
  and an institute slug, accepts `gallery` only for `InstituteGalleryPage`; a top-level page with slug `setu`,
  `vidya-setu` or `institutes` is still refused (FR-014); `setu_check_names` exit 0 clean, exit 1 with
  each collision kind listed
- [X] T039 [US4] `apps/api/institute/paths.py`: `child_slugs()` (slugs of children of every `InstitutePage`, both locales)
- [X] T040 [US4] `apps/api/setu/services.py`: `_address_for` uses `addresses.RESERVED`, `TAKEN_SLUGS` (old
  `/setu` words, kept) and `institute.paths.child_slugs()` (no refusal needed, see contracts/api.md)
- [X] T041 [US4] `apps/api/cms/models.py` `reserved_slug_error` (every page form uses it): pages under `InstitutePage` refuse `setu.addresses.name_taken()`
  (lazy import) except `gallery` for `InstituteGalleryPage`; message in the admin's language
- [X] T042 [US4] `apps/api/setu/management/commands/setu_check_names.py`; `apps/api/core/management/commands/setup_site.py`
  runs it as a step (failure reported like the other steps, never stops the deploy)
- [X] T043 [P] [US4] Web: `setu.errors.name_reserved` — not needed: the API never answers it (contracts/api.md)
- [X] T044 [US4] `just verify --fast`; commit `feat: one set of names under /institute (026c US4)`

## Phase 8: Polish & cross-cutting

- [X] T045 [P] Docs: `docs/05-information-architecture.md` (replace the five old rows with the new map), `docs/11-vidya-setu.md`
  part 10 addresses, `docs/04-roles-permissions.md` staff menu name, `docs/09-ops.md` (go-live mark, `setu_check_names`),
  `CLAUDE.md` setu section (addresses, `addresses.py`/`setu-paths.ts`, centre flag)
- [X] T046 [P] Coordination: a Log entry for home-cloud `docs/07-coordination.md` (by PR there): after deploy run
  `sudo hc-apps manage setu_brand_centre <Shreeji's slug>` once; `setup_site` gains a name check
- [X] T047 `specs/026c-shreeji-tutorials/validation.md` (format of `specs/005-learner-progress/validation.md`): guards, redirect
  table, E2E, budgets; roadmap 026c → ✅ at merge
- [ ] T048 `/ui-review /institute` and `/institute/work` (360 px, en/hi, light/dark), then `/slice-wrapup`

## Dependencies
- T002–T005 before US2–US5. US1 is independent (can ship alone).
- US3 before US5 (walks need the moved routes) and before US2 (the door links to moved routes; T017 `CmsRoute`).
- US2 T029 (migration) before T030–T033; T031 before T014's live use (proxy falls back to no centre until it exists).
- US4 needs T004 and T039; independent of US2's UI.

## Parallel examples
- Foundational: T002 ∥ T003 ∥ T005 (different files), then T004.
- US1: T006 ∥ T007 ∥ T010 ∥ T011, then T008 → T009.
- US3: T013 ∥ T021 ∥ T022 while T016 moves routes.
- US2: T028 ∥ T034 (component with fixtures) after T029.

## Implementation strategy
MVP = US1 (the name) — visible at once, no address change. Then US3+US5 together (one deploy: moved routes + redirects +
walks), then US2 (door), then US4. Each phase ends green and committed; CI with `full-ci` once, at wrap-up.
