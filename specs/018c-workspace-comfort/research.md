# Research: Workspace comfort (Slice 018c)

Format as in `specs/000-foundation/research.md`: Decision · Rationale · Alternatives.

## R1 · Page templates reuse the article "Start from" pattern

- **Decision:** `cms/starters.py` (like `blog/starters.py`): `CHOICES`, `TEXTS[en|hi]`, `body(template, language)`
  returning raw StreamField data. A `StandardPageForm(CmsPageForm)` adds the unbound `start_from` field (create only,
  popped when `instance.pk`) and fills `page.body` in `save()` when the body is empty. `StandardPage.base_form_class`
  points at it; other page types keep `CmsPageForm`.
- **Rationale:** the pattern is proven in slice 018 (R8): nothing stored, bilingual placeholders, only on create.
- **Alternatives:** Wagtail "page copy" from template pages kept in a hidden tree (stores pages staff can break,
  shows in search and sitemaps); a `PageTemplate` snippet editors can change (more than asked; the owner asked for
  the four compositions in the docs).

## R2 · Templates must pass full validation unchanged

- **Decision:** every template body passes `PageBodyBlock().clean()` (the publish-time check) and renders through
  the API serializer; blocks that need a choice start with a source that needs none:
  - Course carousel `source="newest"` with a heading placeholder that says to switch to the subject
    (`source="subject"` with no subject fails `CourseCarouselBlock.clean`).
  - Instructor spotlight `source="all"`, Testimonials `source="latest"`, Q&A highlights `source="latest"`,
    Learning-path showcase `paths=[]` (renders nothing until chosen, as the default home does, 016 R10).
  - No block whose image is required (Image + text split): Campaign's "text and image" becomes a Section `1-1`
    with two text columns (the editor adds a Figure); Hero uses `centered` (image optional).
  - CTA banner with `buttons=[]`; Hero buttons left empty (both optional).
- **Rationale:** FR-003 (a draft saves, published unchanged renders). Wagtail defers required *page* fields on draft
  saves, but block validation is not deferred, so a template with an empty required chooser would block the first
  save.
- **Alternatives:** relaxing block rules for templates (changes a rule, FR-018).

Final compositions (supersede the spec's FR-004 wording where they differ):

| Template | Blocks |
|---|---|
| About | Hero (centered) · Rich text (our story) · Feature grid (3 values) · Instructor spotlight (all, grid) · Timeline (3 goals) · Testimonials (latest) · CTA banner |
| Contact | Heading + intro · Contact & map · FAQ (3 questions) · CTA banner |
| Subject landing | Hero (centered) · Course carousel (newest, "choose the subject") · Learning-path showcase (empty) · Q&A highlights (latest) · FAQ · CTA banner |
| Campaign/landing | Hero (centered) · Section 1-1 (two rich-text columns) · Feature grid · Stats (3) · Testimonials (latest) · FAQ · Button row |

## R3 · List search: database filter on every snippet viewset

- **Decision:** every `SnippetViewSet` sets `search_fields` and `search_backend_name = None` (a plain `icontains`
  ORM filter, as `SavedBlockViewSet` already does). None of these snippets is in the search index
  (`WAGTAILSEARCH_BACKENDS` is the database backend; the models aren't `index.Indexed`).
- **Fields:** Subject/Tag/Blog category/Learning path `name`; Instructor `name`; Author `name`; Testimonial `name`,
  `quote`; Announcement `message`; Saved block `name`; Navigation menu `key`; Footer: language only (one per
  language; search on its column titles is meaningless, so the guard test allow-lists it with that reason);
  Partner institute `name`; Videos already search; the queues (Comments, Suggestions, Donations) get search on
  their main text where missing.
- **Guard:** `workspace/tests/test_list_search.py` walks every registered snippet viewset
  (`wagtail.snippets.models.get_snippet_models()` → `model.snippet_viewset`) and fails unless it has
  `search_fields` (allow-list: permanent, explained exceptions only), then searches a created item by part of its
  name through the list URL (SC-002).
- **Alternatives:** indexing the snippets (`index.Indexed` + `update_index`): more moving parts for lists of tens
  to hundreds of rows.

## R4 · Filters

- **Decision:** Wagtail already shows a **Locale** filter on translatable snippet lists (generic `IndexView`,
  `locale` handling), so "by language" needs nothing. Announcements get a `WagtailFilterSet` with a `when`
  choice filter (Showing now: `starts_at ≤ now < ends_at`; Scheduled: `starts_at > now`; Ended: `ends_at ≤ now`)
  and `level`. **Saved blocks:** `purpose` turned out to be free text ("where it is meant to go"), not a
  fixed list, so a filter can't offer choices; instead the list's search covers `name` and `purpose` ("footer"
  finds blocks meant for the footer). Decided while building US2.
- **Alternatives:** date-range filters on Announcements (staff think in "now / later / over").

## R5 · Hindi to update: derived from Wagtail's log, no new table

- **Decision:** `workspace/hindi.py` holds the rule; nothing is stored beyond log entries.
  - **English published by a person:** the latest `wagtail.publish` log entry with a `user` for the English item
    (`PageLogEntry` for pages, `ModelLogEntry` for Saved blocks). The YouTube sync publishes with
    `log_action=False` (`ytsync/writer.py`), seeds write `last_published_at` directly: neither leaves a
    person's publish entry, so neither counts (clarification 2).
  - **Hindi last update:** the latest of the Hindi item's `last_published_at`, its latest
    `workspace.hindi_up_to_date` log entry, and (never published) its `wagtail.create` log entry.
  - **Up to date** is a custom log action (`register_log_actions` hook, label "Marked up to date with English"):
    it shows in the Hindi page's own history and in Wagtail's site history report, with who and when. *Decided
    while building:* no `AuthEvent` record as well: that trail is for sign-in and account-security events (its
    choices would need an accounts migration), and the Wagtail log already is the record of content actions.
  - One annotated query per kind (pages, Saved blocks): Hindi rows joined to English rows on `translation_key`
    (English live), `Subquery(Max(timestamp))` on log entries; the count is `.count()` of the same queryset.
- **Who:** a new permission `workspace.update_hindi` ("Can see and mark Hindi to update") granted to Admin and
  Content Editor in a data migration (Super Admins are superusers). The kind is `allowed` by that permission; rows are
  limited to Hindi pages the person may edit (`PagePermissionPolicy().instances_user_has_any_permission_for(user,
  ["change"])`) and to Saved blocks if they hold `cms.change_savedblock`.
- **Rationale:** permission-based, as the other workspace pages (015); log entries already exist for every person's
  publish; the mark is visible where staff already look (page history).
- **Alternatives:** a `HindiReviewMark` table (a second record of something the log already holds; the workspace
  stores no rows, 015 data-model); comparing `last_published_at` on both sides (counts the YouTube sync and seeds,
  against clarification 2); wagtail-localize's own "out of date" state (only covers pages translated through
  wagtail-localize, not Hindi pages made by hand or by `translate_copy`).
- **wagtail-localize sync:** when a person publishes the English with "Sync translated pages" and the Hindi gets
  published by that sync, the Hindi `last_published_at` moves forward: it counts as updated (a person chose it).

## R6 · Hindi to update list page

- **Decision:** `HindiToUpdateView(WorkspacePage)` at `/cms-admin/reports/hindi/` (GET list) and
  `POST /cms-admin/reports/hindi/<kind>/<id>/up-to-date/` (CSRF, permission + edit-permission on that item, then
  log + audit, redirect back with a success message). Rows newest English change first, paginated 50.
  Edit links: pages → `wagtailadmin_pages:edit` (wagtail-localize swaps in its translation editor for synced
  translations); Saved blocks → the snippet edit URL. The attention kind `hindi` (order 30, icon `globe`) links here.
- **Menu:** a Reports item (`register_reports_menu_item`, `PermissionMenuItem`), shown by the same permission; the
  Reports submenu is already placed by `workspace/menu.py`, so no `GROUPS`/`ORDER` change.

## R7 · Quick actions: a small registry like attention

- **Decision:** `workspace/quick_actions.py`: `register(key, label, icon, order, url)` where `url(request)` returns
  the target or `None` (hidden). Apps register their own from `wagtail_hooks.py` with the checks their forms make:
  - blog: New article (English / Hindi): the language's `BlogIndexPage` exists and
    `permissions_for_user(user).can_add_subpage()` → `blog_new_article` (same as `NewArticleItem`).
  - cms: New page: English `HomePage` + `can_add_subpage()` → `wagtailadmin_pages:add` `cms/standardpage/<home>`.
  - courses: New course: English `CoursesIndexPage` + `can_add_subpage()` → `add` `courses/coursepage/<index>`.
  - videos: Upload video / Add YouTube video: `VideoViewSet.permission_policy.user_has_permission(user, "add")` →
    the viewset's `add` / `youtube` URLs.
  - `QuickActionsPanel` (order 0, before Getting started) renders the shown ones as Wagtail buttons; nothing when
    none is shown.
- **Rationale:** each app keeps its own rule (as with attention kinds); FR-015 "same check as the form" is tested
  per role by requesting each shown URL (200) and each hidden one (403/redirect) (SC-005).
- **Alternatives:** a hard-coded list in `workspace/panels.py` (imports every app's models into the workspace).

## R8 · Nothing reaches the public website

- **Decision:** no web, API or OpenAPI change. `just gen-client` must produce no diff; the public JS, LCP and CLS
  budgets are untouched by construction (SC-006); CI's Lighthouse still runs on `main`.
