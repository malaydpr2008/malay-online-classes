# Tasks: Workspace comfort (Slice 018c)

**Input**: Design documents from `specs/018c-workspace-comfort/` (spec, plan, research R1–R8, data-model, contracts/admin.md)
**Tests**: required (constitution III: every story has an acceptance test; quick actions and Hindi to update carry
permissions, tests first).

**Order:** US2 before US1 (both P1; US2 is smallest and its guard test comes first, plan § Delivery order), then US3,
US4. Commit after each story: `feat: … (018c USx)`; run `just verify --fast` per story (`MYPY_CACHE_DIR=/tmp/mypy-cache`
in the dev VM), `just verify` after the story with E2E (US4, which also carries the US1 E2E).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Create `specs/018c-workspace-comfort/validation.md` (format of `specs/018b-editor-comfort/validation.md`) with a "Budgets" note: no `apps/web` change planned, so the budgets are measured by CI on `main` only
- [X] T002 Set the slice status to 🟦 in `docs/08-slice-roadmap.md` (table row 018c)

## Phase 2: Foundational

No shared blocking work: each story's code lives in its own phase (`cms/starters.py` US1, viewsets US2, `workspace/hindi.py` US3, `workspace/quick_actions.py` US4).

---

## Phase 3: User Story 2 · Every list in the workspace can be searched (Priority: P1) 🎯 MVP

**Goal**: every snippet list searches by name; Announcements filter by when/level, Saved blocks by purpose (R3, R4).
**Independent test**: for every registered snippet list, an item is found by part of its name; Announcements "Scheduled" shows only future ones.

### Tests (write first)
- [X] T003 [P] [US2] Guard + search tests in `apps/api/workspace/tests/test_list_search.py`: (a) walk `wagtail.snippets.models.get_snippet_models()` → each `model.snippet_viewset`; fail naming the model unless `search_fields` is set or the model is in `NO_SEARCH = {"cms.Footer": "one per language; nothing to search"}` (explained, permanent); (b) parametrised over Subject, Tag, Instructor, LearningPath, Testimonial, Announcement, SavedBlock, NavigationMenu, BlogCategory, Author, PartnerInstitute, VideoAsset: as an Admin (staff 2FA session helper from `workspace/tests/conftest.py`), create a target named "Zebra Crossing 1" and a control "Mango", `GET <list url>?q=ebra cro` → target shown, control not (case-insensitive, part of the name); (c) a Hindi Subject "गणित अभ्यास" found by `q=गणित`
- [X] T004 [P] [US2] Filter tests in `apps/api/cms/tests/test_snippet_filters.py`: at a frozen time (`freezegun` or `django.utils.timezone` patch as other cms tests do), three announcements (showing now: starts past, ends future; scheduled: starts future; ended: ends past); `?when=now|scheduled|ended` each shows exactly its one; `?level=` filters (Saved blocks: purpose is free text, searched instead, research R4)

### Implementation
- [X] T005 [P] [US2] `apps/api/courses/wagtail_hooks.py`: `search_fields = ["name"]` and `search_backend_name = None` on Subject, Tag, Instructor, LearningPath viewsets (check each model's name field; use `title` where the model has no `name`)
- [X] T006 [P] [US2] `apps/api/cms/wagtail_hooks.py`: Testimonial `search_fields = ["name", "quote"]`; Announcement `search_fields = ["message"]` + `filterset_class = AnnouncementFilterSet` (a `WagtailFilterSet` with `when` = ChoiceFilter `now|scheduled|ended` using `timezone.now()`: now `starts_at <= now < ends_at`, scheduled `starts_at > now`, ended `ends_at <= now`; plus `level`); NavigationMenu `search_fields = ["key"]`; SavedBlock `search_fields = ["name", "purpose"]`; every one `search_backend_name = None`
- [X] T007 [P] [US2] `apps/api/blog/wagtail_hooks.py`, `apps/api/institute/wagtail_hooks.py`: add `search_backend_name = None` where missing (BlogCategory, Author keep `["name"]`); PartnerInstitute `search_fields = ["name"]`
- [X] T008 [P] [US2] Queues `apps/api/engagement/wagtail_hooks.py`, `apps/api/qa/wagtail_hooks.py`, `apps/api/donations/wagtail_hooks.py`: add `search_fields` on the main text where missing (comment `body`, suggestion `question`, donation `name`/`message`; check field names) with `search_backend_name = None`; existing filters unchanged
- [X] T009 [US2] Run T003–T004 green, `just verify --fast`, commit `feat: search and filters on every workspace list (018c US2)`

---

## Phase 4: User Story 1 · A new page starts from a template (Priority: P1)

**Goal**: "Start from" on a new standard page fills an empty body with About / Contact / Subject landing / Campaign in the page's language (R1, R2).
**Independent test**: create "About us" with Start from = About under the English and the Hindi home; the body holds the About blocks with that language's placeholders; editing shows no choice.

### Tests (write first)
- [X] T010 [P] [US1] `apps/api/cms/tests/test_starters.py`: (a) `TEXTS["en"].keys() == TEXTS["hi"].keys()`; (b) for each key in `starters.CHOICES` (non-empty) × `en`/`hi`: `PageBodyBlock().to_python(body)` then `.clean()` raises nothing; (c) every block `type` used is in `PageBodyBlock.child_blocks`; (d) the block order per template equals the research R2 table; (e) publish a StandardPage built from each template in en and hi and `GET /api/v1/cms/pages/?path=…` (as the existing cms API tests do) answers 200
- [X] T011 [P] [US1] `apps/api/cms/tests/test_standard_page_form.py`: with the admin add view (`wagtailadmin_pages:add cms standardpage <home>`), POST title "About us" + `start_from=about` + action save draft → page body types equal the About order with English placeholder text; same under the Hindi home → Hindi text; POST with a block already in the body + `start_from=about` → body unchanged; GET edit view → no `start_from` field; LegalPage add form → no `start_from` field

### Implementation
- [X] T012 [US1] Create `apps/api/cms/starters.py` (pattern of `apps/api/blog/starters.py`): `CHOICES = [("", "Empty page"), ("about", "About"), ("contact", "Contact"), ("subject", "Subject landing"), ("campaign", "Campaign / landing")]`; `TEXTS["en"|"hi"]` placeholders; `body(template, language) -> list[Raw]` per research R2: About = hero(centered) · rich_text · feature_grid(3 items) · instructor_spotlight(source "all", variant "grid") · timeline(3 items) · testimonials(source "latest") · cta_banner(buttons []); Contact = heading · contact_map · faq(3 items) · cta_banner; Subject = hero · course_carousel(source "newest", heading asks to choose the subject) · path_showcase(paths []) · qa_highlights(source "latest") · faq · cta_banner; Campaign = hero · section(layout "1-1", two rich_text columns; read `cms/blocks/section.py` for the raw shape) · feature_grid · stats(3 items) · testimonials · faq · button_row (read `cms/blocks/button_row.py` and `cms/blocks/cta.py` for the button shape with style/size/icon)
- [X] T013 [US1] `apps/api/cms/models.py`: `StandardPageForm(CmsPageForm)` with `start_from = forms.ChoiceField(choices=starters.CHOICES, required=False, label="Start from", help_text="Fills an empty page with a starting layout you can change freely")`, popped when `self.instance.pk`; `save()` fills `page.body = starters.body(choice, parent locale language)` only when `not page.body`; `StandardPage.base_form_class = StandardPageForm`; place the field after the title in `content_panels` if Wagtail needs a panel for unbound fields (check how `ArticlePage` shows `start_from`)
- [X] T014 [US1] Run T010–T011 green, `just verify --fast`, commit `feat: Start from templates for new standard pages (018c US1)`

---

## Phase 5: User Story 3 · Hindi that fell behind shows on the dashboard (Priority: P2)

**Goal**: attention kind `hindi` + list + "Up to date" mark, derived from Wagtail's log (R5, R6).
**Independent test**: a person publishes an English page with a Hindi version → dashboard "Hindi to update · 1"; Up to date → 0; publish English again → 1; publish Hindi → 0; YouTube sync change → unchanged.

### Tests (write first)
- [X] T015 [P] [US3] `apps/api/workspace/tests/test_hindi.py` (factories from existing cms/courses tests; publish "by a person" = `revision.publish(user=admin)` which logs `wagtail.publish` with a user): (a) English StandardPage + Hindi copy (same `translation_key`) both published, then English published again by a person → `hindi.waiting(admin)` lists the Hindi page, `count == 1`; (b) Hindi published after → 0; (c) Hindi draft `save_revision()` only → still 1; (d) `hindi.mark(admin, item)` → 0, and a `PageLogEntry` with action `workspace.hindi_up_to_date` and user admin exists (no `AuthEvent`: research R5); (e) English published by a person again after the mark → 1; (f) English published with `log_action=False` (as `ytsync/writer.py`) → no change; (g) a ytsync fixture run (`ytsync/tests/factories.run`) changing a lesson title → count unchanged; (h) no Hindi version, or a Hindi-only article → 0; (i) English unpublished → 0; English or Hindi page deleted → 0; (j) Hindi never published, created before the English person-publish → listed; (k) SavedBlock en/hi: English published by a person → listed with kind `saved_block` and the snippet edit URL; (l) Content Editor with page permissions on one subtree sees only Hindi pages there; Writer and Reviewer: kind absent from `attention.counts`, `GET /cms-admin/reports/hindi/` refused, POST mark refused; Content Editor POST mark on an item outside their pages → 404; (m) `django_assert_max_num_queries` on `hindi.count(user)` ≤ 4 with 30 waiting pages
- [X] T016 [P] [US3] Migration test in `apps/api/workspace/tests/test_hindi.py`: groups Admin and Content Editor hold `workspace.update_hindi`; Reviewer and Writer don't

### Implementation
- [X] T017 [US3] `apps/api/workspace/models.py`: add `("update_hindi", "Can see and mark Hindi to update")` to `Access.Meta.permissions` and `UPDATE_HINDI = "workspace.update_hindi"`; `apps/api/workspace/migrations/0003_update_hindi.py`: alter options + data migration granting it to "Admin" and "Content Editor" (pattern of `0002_grant_roles.py`, reversible); update the module docstring (marks are log entries, still no rows of its own)
- [X] T018 [US3] Create `apps/api/workspace/hindi.py`: `MARK_ACTION = "workspace.hindi_up_to_date"`; `Item` dataclass (kind, hindi, english, english_changed_at, english_by, hindi_updated_at, edit_url, english_url); `_pages(user)`: Hindi `Page` rows (`locale__language_code="hi"`) limited to `PagePermissionPolicy().instances_user_has_any_permission_for(user, ["change"])`, annotated with `Subquery` on the English page (`translation_key`, `locale__language_code="en"`, `live=True`) and `Max` over `PageLogEntry` (`action="wagtail.publish"`, `user__isnull=False`) for the English, and for the Hindi `Greatest(Coalesce(last_published_at, created log timestamp), Coalesce(mark timestamp, epoch))`; filter english > hindi; `_saved_blocks(user)` the same over `ModelLogEntry` (content type of `SavedBlock`, `object_id` as string) when `user.has_perm("cms.change_savedblock")`; `waiting(user) -> list[Item]` newest English change first; `count(user) -> int` (two `.count()` queries); `mark(user, kind, pk, request=None)`: raise `Http404` unless the item is in `waiting(user)`, then `log(instance=hindi, action=MARK_ACTION, user=user)`
- [X] T019 [US3] `apps/api/workspace/wagtail_hooks.py`: `register_log_actions` hook registering `MARK_ACTION` with label "Marked up to date with English"; `attention.register(key="hindi", label="Hindi to update", icon="globe", order=30, count=hindi.count, allowed=lambda u: u.is_active and u.has_perm(UPDATE_HINDI), url=lambda: reverse("workspace:hindi"))`; URLs `hindi/` (`views.HindiToUpdateView`, name `hindi`) and `hindi/<str:kind>/<int:pk>/up-to-date/` (`views.mark_up_to_date`, name `hindi_mark`, POST only); a Reports `PermissionMenuItem("Hindi to update", …, UPDATE_HINDI, name="hindi-to-update", icon_name="globe", order=940)`
- [X] T020 [US3] `apps/api/workspace/views.py`: `HindiToUpdateView(WorkspacePage)` (permission `UPDATE_HINDI`, title "Hindi to update", Django `Paginator` 50) and `mark_up_to_date` (`require_POST`, permission check, `hindi.mark`, `messages.success(request, "Marked up to date")`, redirect to the list keeping `?p=`); template `apps/api/workspace/templates/workspace/hindi.html` (pattern of `learners.html`): table with title, type (`page.specific_class._meta.verbose_name` or "Saved block"), English published + by whom, Hindi last updated (Asia/Kolkata), buttons Edit Hindi, View English, and a CSRF form button "Up to date"; empty state "Every Hindi page is up to date"
- [X] T021 [US3] Volume for SC-004: `apps/api/workspace/management/commands/seed_workspace.py` gains `--hindi N` (dev/CI only, `refuse_in_production`): N English+Hindi StandardPage pairs under the seeded homes, 10 % with a person-published English change after the Hindi; extend `just workspace-load` (or its script) to time the dashboard and `/cms-admin/reports/hindi/` cold and warm
- [X] T022 [US3] Run T015–T016 green, `just verify --fast`, commit `feat: Hindi to update on the dashboard (018c US3)`

---

## Phase 6: User Story 4 · Quick actions on the dashboard (Priority: P2)

**Goal**: a first dashboard row of quick actions, each shown only when the person passes its form's check (R7).
**Independent test**: Admin sees six, Writer two, Reviewer none; every shown URL opens (200) for that person.

### Tests (write first)
- [X] T023 [P] [US4] `apps/api/workspace/tests/test_quick_actions.py`: with the seeded roles and pages (`seed_cms`, blog indexes, courses index), for Super Admin, Admin, Content Editor, Reviewer, Writer: `quick_actions.shown(request)` keys equal contracts/admin.md's table (Super Admin/Admin/Content Editor: `article-en, article-hi, page, course, video-upload, video-youtube`; Reviewer: none; Writer: `article-en, article-hi`); for each shown action `client.get(url, follow=True)` ends 200 on the form; the dashboard HTML contains each shown label and no hidden one, and no `workspace-quick-actions` element for the Reviewer; deleting the Hindi blog index hides `article-hi`; deleting the courses index hides `course`

### Implementation
- [X] T024 [US4] Create `apps/api/workspace/quick_actions.py` (pattern of `workspace/attention.py`): `Action(key, label, icon, order, url: Callable[[HttpRequest], str | None])`, `register(...)`, `shown(request) -> list[tuple[Action, str]]` in order, computed once per request (request attribute cache)
- [X] T025 [P] [US4] Register actions: `apps/api/blog/wagtail_hooks.py` `article-en` "New article (English)" / `article-hi` "New article (Hindi)" (the `NewArticleItem` check per language → `reverse("blog_new_article", args=[lang])`), order 10/11, icon `doc-full`; `apps/api/cms/wagtail_hooks.py` `page` "New page" (English `HomePage` + `can_add_subpage()` → `wagtailadmin_pages:add` `cms`, `standardpage`, home pk), order 20, icon `doc-empty`; `apps/api/courses/wagtail_hooks.py` `course` "New course" (English `CoursesIndexPage` + `can_add_subpage()` → add `courses`, `coursepage`), order 30, icon `list-ul`; `apps/api/videos/wagtail_hooks.py` `video-upload` "Upload video" / `video-youtube` "Add YouTube video" (`VideoViewSet` `permission_policy.user_has_permission(user, "add")` → the viewset's `add` / `youtube` URL names), order 40/41, icon `media`
- [X] T026 [US4] `apps/api/workspace/panels.py`: `QuickActionsPanel(Component)` (`name="workspace_quick_actions"`, `order=0`, template `workspace/panels/quick_actions.html`: a `nav` with `aria-label="Quick actions"`, Wagtail `button button-secondary` links with icons, `data-testid="workspace-quick-actions"`, renders nothing when empty); `apps/api/workspace/wagtail_hooks.py` `dashboard_panels`: `[QuickActionsPanel(), ChecklistPanel(), AttentionPanel(), KpiPanel(), *kept]`; spacing in `apps/api/workspace/static/workspace/workspace.css` (tokens already there; the colour guard test must stay green)
- [X] T027 [US4] E2E `apps/web/e2e/admin-workspace-comfort.spec.ts` (import `test`/`expect` from `e2e/helpers/test.ts`; admin sign-in helper as the existing admin specs): (a) Admin dashboard shows the six quick actions; "New page" opens the standard page form; fill title "About template e2e", Start from = About, Save draft; the editor shows the hero and testimonials blocks; record the time from opening the form to the saved draft (SC-001, < 1 min) in `validation.md`; (b) a Writer's dashboard shows only the two article actions; (c) Admin publishes an English seeded page with a Hindi version, the dashboard shows "Hindi to update", the list's Up to date removes it
- [ ] T028 [US4] Run T023 green, `just verify` (with E2E against the CI stack from the host), commit `feat: dashboard quick actions (018c US4)`

---

## Phase 7: Polish & Cross-Cutting

- [X] T029 [P] `docs/05-information-architecture.md` § Staff workspace: mark the four 018c items *(018c, built)* with what was built (Start from list, filters, Hindi to update rule: person publishes, Up to date mark, Saved blocks; quick actions per role); Dashboard list: add "Quick actions" first and "Hindi to update" to Needs your attention
- [X] T030 [P] `docs/06-cms-blocks.md` § Page templates: the four compositions (research R2 table), built in `cms/starters.py`; `docs/04-roles-permissions.md`: `workspace.update_hindi` (Super Admin, Admin, Content Editor)
- [X] T031 [P] `CLAUDE.md`: a short "Workspace comfort (slice 018c)" section (starters, list-search guard and its allow-list, `workspace.hindi` rule + log action, `quick_actions` registry, `seed_workspace --hindi`)
- [X] T032 `just gen-client` → no diff (OpenAPI unchanged); `just seed-workspace --hindi 2000` + `just workspace-load` timings into `validation.md` (SC-004: < 1 s)
- [ ] T033 Run quickstart.md steps 1–4 on the dev VM; then `/slice-wrapup`

## Dependencies

- Setup → US2 → US1 → US3 → US4 → Polish (sequential by commit; the stories touch different files except `wagtail_hooks.py` files shared by US2 and US4 and `workspace/wagtail_hooks.py` shared by US3 and US4).
- Stories are independent in behaviour: any one can ship alone. US4's E2E also covers US1 and US3 (one admin spec, one sign-in).

## Parallel opportunities

- US2: T003 ∥ T004, then T005 ∥ T006 ∥ T007 ∥ T008 (different files).
- US1: T010 ∥ T011.
- US3: T015 ∥ T016.
- Polish: T029 ∥ T030 ∥ T031.

## Implementation strategy

MVP = US2 (list search: smallest, every editor benefits at once). Then US1 (the Owner's main ask), US3, US4. Each
story is committed green; the PR carries all four (one slice, one PR).
