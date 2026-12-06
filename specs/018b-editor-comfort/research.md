# Research: Editor comfort (Slice 018b)

Decisions taken while planning. Each names what was chosen, why, and what was rejected. Facts were read from the code
on `main` at `00353c9e` and from Wagtail 8.1 in the API's virtualenv.

## R1 · "May open the admin" is Wagtail's `access_admin` permission, sent as one boolean
- **Decision:** `GET /api/v1/me/session/` adds `user.can_admin` = `user.has_perm("wagtailadmin.access_admin")`
  (superusers included). Nothing else about roles is sent; visitors still get `user: null`.
- **Why:** `is_staff` is true for every staff role (`accounts/roles.py`: only Student is non-staff), including Front
  Desk, Accountant, Teacher and Instructor, which have no admin access yet (spec Assumptions). `access_admin` is the
  exact gate of `/cms-admin/` (before the 2FA policy, which still runs when the link is followed: FR-006).
- **Rejected:** sending `is_staff` (shows a link that leads to "permission denied" for institute roles); sending the
  role list (more than the header needs, FR-001).

## R2 · Both links are shell-script HTML, not React: no JavaScript bytes on any page
- **Decision:** the server `SiteShell` renders, once per page, two hidden, already-translated, kit-styled pieces:
  `<template data-staff-menu>` (the "Admin workspace" menu item, `href="/cms-admin/"`) and
  `<a hidden data-staff-edit>` (the floating "Edit this page" pill). The shell script (`enhance-script.ts`), after
  `window.mocSession` resolves to a user with `can_admin`:
  1. clones the menu item into `#account-menu` (before "Sign out") when the avatar menu exists, watching for it with
     the script's existing observer (the menu is client-rendered after hydration);
  2. reads the page's `[data-edit-page]` mark, asks `GET /api/v1/me/pages/{id}/edit-link/` once per id, and on 200
     sets the pill's `href` and shows it; on 404 it stays hidden. It re-checks when client-side navigation inserts a
     new mark, and hides the pill when a page has no mark.
- **Why:** the home JS budget (≤ 150 KB, measured by summing `<script src>` files: `scripts/home-js.mjs`) is ~37 B
  from its limit. The shell script ships inline as HTML (CLAUDE.md § CMS) and already owns the session promise; labels
  reach it as server-rendered text, the established pattern (`data-next-label`, `continue-learning`). Visitors pay
  nothing beyond two tiny hidden elements; the one extra request happens only for `can_admin` users (FR-004).
- **Rejected:** rendering the item inside `AccountMenu` (client chunk grows on every page; 016a lesson: importing a kit
  file cost ~600 B); passing it as `children` to `AccountMenu` (smaller, still a chunk change for a staff-only item);
  a React island for the pill (a new client component in the shell).

## R3 · The page mark is the Wagtail page id, rendered by one server component
- **Decision:** every page payload the web renders gains `page_id` (the id of the version actually shown: the English
  page when a Hindi URL falls back). Only the CMS payload has `id` today; courses, lessons, masterclasses, articles,
  blog, Answers, Questions, Donate and the courses index payloads carry `key` only. A server component
  `components/shell/EditMark.tsx` renders `<span hidden data-edit-page="{id}">`; each route that shows one page adds
  it: `[[...slug]]` (home, standard, legal, institute, gallery), `courses`, `courses/[course]`,
  `courses/[course]/[lesson]`, `masterclass/[course]` (the course), `answers`, `answers/[question]`, `blog` (first page
  only), `blog/[article]`, `donate`. List pages (`/blog/page/N`, category, tag, author), subjects and paths (snippets),
  search, account and auth pages get none.
- **Chapters** have no page of their own on the site (lesson URLs skip the chapter, ADR-0008): a lesson's link opens
  the lesson; the course page's opens the course (its chapters are its children in the editor). The spec's mention of
  chapters is corrected accordingly.
- **Why:** a page id is not secret (it appears in the admin's URLs only) and lets the API answer with one lookup. The
  mark is cache-safe: the same for everyone (FR-004).
- **Rejected:** `translation_key` + locale (needs a fallback resolution the payload already did); building the edit URL
  in the web (the API owns admin URLs, `reverse("wagtailadmin_pages:edit")`).

## R4 · "May edit this page" is asked per page, answered yes/no (clarification 2026-12-06)
- **Decision:** `GET /api/v1/me/pages/{id}/edit-link/` → `200 {"edit_url": "/cms-admin/pages/{id}/edit/"}` when the
  user has `access_admin` and `page.permissions_for_user(user).can_edit()`; otherwise `404` (also for anonymous users,
  unknown ids and pages they may not edit, so the answer reveals nothing). `Cache-Control: private, no-store`. Scoped
  throttle `edit_link` (60/min per user) like other `/me/` writes' scopes.
- **Why:** Wagtail's own page permission policy (Writers: own articles; Editors: content) is the one source of truth;
  the web never re-implements it (constitution I).

## R5 · Picker help: one registry, applied to every body stream; pictures by API block type
- **Decision:** `cms/blocks/help.py` holds `BLOCK_HELP: dict[str, str]` (API block type → one sentence). Every body
  stream (`LibraryStreamBlock` and the lesson, article, Section-column and Columns streams) calls
  `apply_picker_help(self)` in `__init__`, which sets on each child block instance
  `meta.description` (from the registry) and `meta.preview_template = "cms/block_preview.html"`. Wagtail 8.1 then marks
  the child previewable (`Block.is_previewable`: a specific preview template) and the picker shows the description
  and an iframe of the preview view. The template shows only
  `{% static "cms/block-previews/<block_def.name>.jpg" %}` (with its alt text = the description), sized to fit.
- **Why:** child `meta` is per instance in Wagtail (`Block.__init__` copies it), so setting it centrally touches no
  block class; the sentences live in one file the Owner can read and edit; the test (R7) compares the registry with
  every stream's children. Wagtail cannot draw our blocks (their look is React on the web; the API's `render()` is
  not the site), so a real screenshot is the only faithful picture (owner decision).
- **Rejected:** a `Meta.description` per block class (descriptions scattered over ~40 files, and built-in blocks
  used as instances need kwargs anyway); Wagtail's global preview template with `preview_value`s (draws the block with
  Django templates, which look nothing like the site).

## R6 · Pictures come from `/dev/blocks` with Playwright, at half scale, as JPEG
- **Decision:** `just block-shots` builds and starts the CI-like stack (as `just ui-shots` does), then a Playwright tool
  spec (`e2e/tools/block-shots.spec.ts`, its own config like `playwright.shots.config.ts`) opens `/en/dev/blocks` in
  light theme at 1280×900, and for every gallery type screenshots its first example (a new `data-shot` wrapper on the
  first sample of each `#gallery-{type}` section) with `deviceScaleFactor: 0.5`, `type: "jpeg"`, `quality: 70`, height
  capped at 1200 CSS px. Files go to `apps/api/cms/static/cms/block-previews/{type}.jpg` and are committed.
- **Size:** about 640 px wide, ~15–40 KB each; ~45 files, ≲ 1.5 MB in the repository. Served by the API's static files
  to the admin only; no public page references them (SC-007, checked by E2E counting requests).
- **Why:** `/dev/blocks` already renders every block with sample content in both languages and themes (FR-025 of 002);
  reusing it keeps one source of examples. The command runs on the host against the VM's CI stack (CLAUDE.md: the VM
  has no Playwright browsers).
- **Rejected:** generating pictures in CI on every push (images would change under people's feet and need committing
  back); WebP via Pillow conversion (one more step for ~30 % less; JPEG is fine for an admin preview).

## R7 · Tests that keep help complete
- **Decision:** API unit tests (`cms/tests/test_picker_help.py`): (a) walk every StreamField of every page and snippet
  model, collect every stream's child names (recursing into Section columns, Columns, Tabs panels…); (b) each name
  has a non-empty `BLOCK_HELP` sentence and a picture file in `cms/static/cms/block-previews/`; (c) each child reports
  `is_previewable` and a description. Exclusions are a short, explained allow-list (`saved_block` placement: never a
  choice the editor sees as a design, it shows the saved block's own name; internal struct children are not stream
  children). (d) Every page model in `get_page_models()` except `wagtailcore.Page` has a non-empty
  `page_description` (FR-021).
- **Why:** a missing picture fails `just verify` immediately and names the block (FR-014).

## R8 · Hindi copies: the admin's `after_create_snippet` hook, plus an idempotent backfill
- **Decision:** `core/translations.py`: `COPIED_SNIPPETS` = Author, BlogCategory, Tag, Subject, Instructor,
  LearningPath, Testimonial; `ensure_copies(instance)` creates, for each other content locale without a translation,
  `instance.copy_for_translation(locale)` and saves it, inside a savepoint (an `IntegrityError` from a concurrent
  save, or a slug already used by another item in that language, is caught, logged with the item's id, and skipped).
  Each copy is recorded with `wagtail.log_actions.log(copy, "wagtail.create")` (as `videos/services.py` does), so
  it appears in the item's history and the audit report: during an admin save Wagtail's active log context supplies
  the editing user; the backfill has no request, so its entries carry no user (constitution VI).
  Wagtail's `after_create_snippet` hook (`core/wagtail_hooks.py`) calls it for those models.
  **Implementation finding (US2):** a `post_save` receiver was tried first and dropped: it fires inside `save()`
  before a cluster model's child rows are written, so a new learning path's Hindi copy had no courses. The hook runs
  after the whole form (item and child rows) is saved, covers every admin creation (including "Copy"), and leaves
  ordinary ORM saves (seeds, tests) alone; seeds call `translate_copy()` and deploys run the backfill. `ensure_all_copies()` loops every item of the seven kinds and returns counts; it runs from
  `setup_site` (every deploy, home-cloud Contract 7) and `manage.py ensure_translations` (by hand, prints counts).
- **Why `copy_for_translation`:** it is how the seeds and `setup_site` already make every snippet translation
  (`seed_blog`, `seed_courses`, `institute/content.py`), so translators edit Hindi copies in the ordinary snippet form,
  as today. wagtail-localize's `TranslationCreator` would put copies under its translation editor and sync them from
  English, overwriting Hindi edits on each sync (against FR-008).
- **Synchronised fields:** behaviour is unchanged (FR-008): the copy starts with the same values; no new syncing.
- **Seeds:** seeds that create an English snippet and then its Hindi copy must now update the copy the signal made
  (set the Hindi name, bio…) instead of creating one, through `core.translations.translate_copy()` (writes the Hindi
  fields while the copy is still untranslated, never over an editor's translation): `seed_blog`, `seed_courses`, `seed_cms` (testimonials),
  `institute/content.py`, `cms/layout_sample.py` are checked; a seed that creates the Hindi row directly with the same
  `translation_key` would hit the unique constraint. Test: every seed runs twice on an empty database in the suite.
- **Public effect:** a Hindi copy with English text is shown as the English item is today (the API localises by
  `translation_key` and shows that copy's text); subjects, categories and authors gain a Hindi row, so their Hindi
  list pages and sitemap languages follow the same rules as seeded ones. No new public surface.
- **Rejected:** letting Hindi pages choose English snippets (owner decision); `on_commit` creation (the chooser opened
  right after a save could miss the copy).

## R9 · Slugs: transliterate Hindi titles on the server; keep the admin's Unicode proposal to detect it
- **Decision:** `core/transliterate.py` `to_latin(text) -> str`: a small table-driven Devanagari → Latin converter in
  common Hindi-in-English spelling, with schwa deletion (word-final, but kept after a cluster ending in r, y or v: chitra, satya; film, dharm lose it; medial in V C _ C V, right to left), nukta letters (ड़ → d, ढ़ → dh,
  फ़ → f, ज़ → z, क़ → q), anusvara/chandrabindu → n, visarga → h, independent आ → aa but matra ा → a, ी → i, ू → u,
  ै → ai, ौ → au, ृ → ri, Devanagari digits → ASCII; Latin text passes through. Then `slugify()`. A sample list in the
  tests is the reference (spec Assumptions): "पढ़ने की आदत कैसे बनाएँ" → `padhne-ki-aadat-kaise-banaen`, "Python के लिए
  शुरुआत" → `python-ke-liye-shuruaat`, "हिंदी" → `hindi`, "भारत" → `bharat`, "गणित" → `ganit`, "विज्ञान" → `vigyan`
  (ज्ञ → gy).
- **Form mixin** `core/slugs.py` `SlugFromTitleMixin` (`slug_source = "title" | "name"`): in `__init__`, on bound data,
  when the slug is empty, or non-ASCII **and** made of the title's letters and digits (the admin's own proposal: its
  script keeps only letters and digits, dropping vowel signs, so a literal comparison would miss it), it replaces the slug with `slugify(to_latin(source))`, adding `-2`, `-3`… until `slug_is_free()` (default:
  no sibling page with it; overridden by the article form (`slug_taken`, reserved words), the lesson form (unique in
  its course) and snippet forms (unique per locale)). A typed non-ASCII slug is left for the existing error
  (`ascii_slug_error`); in snippet forms, whose `SlugField(allow_unicode=False)` rejects it first with Django's
  "Enter a valid slug", the mixin replaces that error with the same message (FR-017). Applied to `BasePage`'s form (standard, legal, home-level pages), `CoursePageForm`,
  `ChapterPage`, `LessonPageForm`, `ArticlePageForm` (replacing its own ASCII-only fill), the Question form, and the
  snippet forms of Author, BlogCategory, Tag, Subject, LearningPath.
- **Only while empty/proposed:** Wagtail's title→slug sync already stops once a page is published or the slug is
  edited; the mixin only acts on the conditions above, so a published page's slug never changes (FR-019).
- **Snippet slugs from names:** `TitleFieldPanel("name", targets=["slug"])` (Wagtail ≥ 5.2) with the slug as a
  `SlugInput`, which syncs while the slug is empty on create and never on edit; Hindi names are then fixed by the mixin.
- **Keep `WAGTAIL_ALLOW_UNICODE_SLUGS` at its default (True):** with it off, Wagtail's script drops Hindi words from a
  mixed title ("python") and the server could not tell that from a typed slug.
- **Rejected:** a transliteration library (`indic-transliteration` gives ITRANS/IAST, e.g. "paDhane", not how people
  spell Hindi in URLs; a dependency for ~80 lines); changing typed Devanagari slugs too (spec FR-017 keeps them refused).

## R10 · Page type descriptions
- **Decision:** `page_description` (Wagtail ≥ 4) on each of the 14 concrete page models, one sentence each, e.g.
  StandardPage "A free page built from blocks: About, Contact, a landing page.", LegalPage "Terms, privacy and other
  policies, with a version and a last-updated date.", ArticlePage "A blog article: cover, text, authors and category.",
  LessonPage "One lesson of a chapter: video, article or downloads." Test: R7 (d).

## R11 · Budgets and checks
- Home JS: no client component changes; the shell script grows by ~1 KB of inline HTML (not counted by
  `home-js.mjs`/Lighthouse script size). CLS: the pill is `position: fixed` (out of flow) and the menu item is added
  inside the closed popover. LCP: the edit-link request happens after `load` (session promise), staff only.
- E2E: `e2e/staff-links.spec.ts` (Admin sees both links and reaches the dashboard and the editor; Writer sees no pill
  on a course but sees it on their own article; Learner and Visitor see neither; Hindi page opens the Hindi editor;
  no request to `block-previews/` on public pages). Admin E2E: `e2e/admin-picker-help.spec.ts` opens a page editor and
  the article editor, hovers blocks, sees description and picture; creates an English author and finds it in a new
  Hindi article's chooser; saves a Hindi-titled draft without a slug.
