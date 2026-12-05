# Research: Blog (Slice 018)

Decisions taken while planning. Each names what was chosen, why, and what was rejected.

## R1 · A new `blog` app beside `courses`, `qa` and `institute`
- **Decision:** `apps/api/blog/` owns `BlogIndexPage`, `ArticlePage`, `BlogCategory`, `Author`, the public rules
  (`blog.public`), the API (`/api/v1/blog/…`), the templates, the workflow setup and the seeds. Other apps learn about
  articles through their existing extension points (engagement targets, search kinds, card kinds, sitemap sections,
  the attention registry).
- **Why:** the same shape as courses and Q&A (one owner per content type, one public read); keeps `cms` generic.
- **Rejected:** `ArticlePage` in `cms` (the app is already broad; the blog has its own rules, API and seeds).

## R2 · One-language articles (ADR-0016)
- **Decision:** articles live in each language's page tree. A bilingual article is a source page plus a
  wagtail-localize translation (shared `translation_key`), in either direction (English → Hindi or Hindi → English).
  A one-language article is created directly under that language's `BlogIndexPage`. The site has no tree sync
  (`WAGTAIL_I18N_ENABLED` only, no `simple_translation` sync), so a Hindi-only page needs nothing special.
- **Identity:** the article's identity is its `translation_key` (as for every content type: `key`). The engagement
  target is the **original** page (the earliest-created live version, `blog.public.original()`), not "the English
  page"; likes and the discussion are therefore shared by both versions whatever the source language.
- **Lists:** `blog.public.listed(language)` returns one row per `translation_key`: the live version in `language`, else
  the original, with `shown_language` and `fallback` flags. Built as one queryset (`Exists` subquery on a live
  translation in `language`), so filtering and paging stay in the database (FR-004).
- **Slugs:** a slug belongs to one article across both blogs: a page form check refuses a slug used by another
  article (different `translation_key`) in either language, so `/blog/x` and `/hi/blog/x` always name one article
  (FR-012, FR-014). Translations keep the source slug (the existing localize behaviour).
- **Other-language URL:** `/blog/{x}` of a Hindi-only article serves the Hindi version with `fallback: true,
  shown_language: "hi"` and a notice; canonical points to `/hi/blog/{x}`; hreflang lists only live versions (FR-015).
  The body is wrapped in `lang="hi"` so fonts, line height and screen readers follow the text, not the URL.
- **Rejected:** forcing an English source with an empty Hindi stub (the owner wants Hindi-first writing); separate
  unrelated pages per language (loses the shared likes and discussion of a bilingual article).

## R3 · Pagination by path, cached pages
- **Decision:** `/blog/page/N` (and `/blog/category/{c}/page/N`, `/tag/…`, `/author/…`); page 1 is the bare list
  address and `/page/1` redirects to it. Every list and article route is ISR (`revalidate = 300`, `dynamicParams`,
  no build-time params), reading API data cached under the `cms` tag.
- **Why:** pages that read `searchParams` render per request (as the catalog does); path segments keep each page a
  cached document, which is what makes page 400 as fast as page 1 (SC-001, SC-002).
- **API paging:** offset paging with a stable order (`published_at DESC, page_id DESC`). At 5,000 rows an offset
  costs microseconds; measured in `validation.md` (`just blog-load`). Keyset paging was rejected: numbered pages
  need offsets anyway.

## R4 · Ordering date and indexes
- **Decision:** `ArticlePage.published_at` (indexed), set once by the `page_published` signal from the original's
  `first_published_at` (translations copy it), so both language versions sort together and a re-publish doesn't move
  an article to the top. `updated_at` comes from `last_published_at` when it is more than a day after
  `published_at` (FR-006).
- **Indexes:** `(published_at DESC, page_ptr_id DESC)` on the article table; category, tag and author filters use the
  FK indexes. Wagtail's own `live`, `locale` and `translation_key` indexes cover the language selection.

## R5 · Writer role, permissions and the "Article review" workflow
- **Decision:** a new group **Writer** (`accounts/roles.py`, staff, so 2FA applies) seeded by a migration with:
  page permission **add** on each `BlogIndexPage` (Wagtail: create pages and edit pages you own; no publish); image and
  document **add** and **choose** on a `Blog` collection, **choose** on the root collection; `view` of video assets
  (the snippet chooser needs a model permission; the Videos menu shows read-only); `view` of categories, tags and
  authors (choosers). Content Editor gets **add + change** on the blog subtree; Reviewer **change + publish**.
- **Workflow:** a Wagtail workflow "Article review" with one `GroupApprovalTask` (Reviewer, Admin, Super Admin),
  assigned to both `BlogIndexPage`s by the same migration (and re-asserted by `setup_site`). A Writer's edit to a live
  page creates a new revision that is not published until approved (FR-020, Wagtail behaviour).
- **Featured flag:** a custom permission `blog.feature_article` held by Content Editor, Reviewer, Admin; the panel is
  hidden from Writers (`FieldPanel(permission=…)`, FR-026).
- **Required at submit/publish (FR-024):** model fields are nullable so drafts save; `ArticlePage.full_clean()` checks
  title, dek, cover, cover alt, category and one author when the page is being published or submitted (Wagtail
  passes the action to the form: `WagtailAdminPageForm.clean` sees `self.is_submitting/is_publishing` via the
  request's `action-*` key). Verified with a test per action.
- **Rejected:** a custom review app (Wagtail workflows already give comments, history and the "awaiting review" list).

## R6 · Waiting work and the menu
- **Decision:** `blog/wagtail_hooks.py` registers attention kind `article_review` (count: in-progress workflow states
  on `ArticlePage` whose current task the user can approve; allowed: holders of `blog.publish_articlepage`-equivalent
  page publish permission; url: Wagtail's workflow dashboard filtered to articles). Menu: a new **Blog** group in
  `workspace/menu.py` (Articles → the blog explorer, Categories, Authors).
- **Writers' view:** the explorer opens at the blog; the dashboard shows the Writer their own drafts and their review
  status (Wagtail's "Your pages in a workflow" panel), nothing else.

## R7 · Scheduled publishing
- **Decision:** a Celery beat entry `cms.publish_scheduled` every minute runs Wagtail's `publish_scheduled`. Publishing
  fires `page_published`, which already triggers the `cms` revalidation and the search and sitemap signals, so a
  scheduled article appears within ~1–2 minutes (FR-022, SC-006). The task is idempotent and short.
- **Rejected:** a cron on the server (one more host dependency; the worker and beat already run in production).

## R8 · Templates
- **Decision:** `blog/templates.py` holds five starting compositions (Tutorial / How-to, News, Story, Photo essay,
  List) as raw StreamField data with placeholder headings in en and hi. The create form has a "Start from" choice
  (form-only field); when the body is empty on first save it is filled from the chosen template. Nothing is stored.
- **Rejected:** Wagtail page copies of template pages (they would sit in the tree and could leak into lists).

## R9 · Tags reuse the course `Tag` snippet
- **Decision:** `ArticleTag` (orderable, like `CourseTag`) points at `courses.Tag`. One tag can gather courses and
  articles later; tag pages here list articles only. Writers choose tags; Content Editors and above create them.
- **Why:** no second vocabulary; Tag is already translatable and indexed for search.

## R10 · Reader page reuses the lesson reader
- **Decision:** headings get ids with `courses.toc.add_heading_ids`; reading time with `courses.reading_time`
  (`stream_text`, 200 wpm en, 150 wpm hi; minimum 1). The page uses the existing `ReaderControls`, `TocHighlighter`,
  `ShareBar`/`ShareEnhancer`, `LikeButton` and `DiscussionLoader`; a new server-only `ReadingProgress` bar is CSS
  (`animation-timeline: scroll()`) with no JavaScript and no bar where unsupported. `FallbackNotice` gains a language
  argument ("Available only in Hindi" / "केवल अंग्रेज़ी में उपलब्ध").
- **Why:** proven code inside the budgets; the article page's JS equals the lesson page's minus the player.

## R11 · Comments email to linked authors
- **Decision:** `engagement.tasks.notify_instructors` becomes `notify_owners`: for courses and lessons the course's
  instructors (unchanged), for articles the authors linked to an active staff account, never the comment's own author.
  Same template family with an article variant (en/hi). `Target.course` stays `None` for articles; moderation is the
  existing queue (Reviewer, Admin).

## R12 · Search, cards, sitemap, feed
- **Search:** `Kind.ARTICLE`; `search.documents._article_versions` (title, dek, category, tags, authors, body text; one
  version per live language); `results._articles` rows with card fields; `public_subset` uses `blog.public`; related
  articles via `search.related.fill` (same kind) after a first pass on shared category and tags (FR-009).
- **Cards:** kind `article` (title, category badge, authors) and kind `blog` for list pages (`home`, `category-{slug}`,
  `tag-{slug}`, `author-{slug}`), drawn by `sharing/render.py` in the page's language (Raqm for Devanagari).
- **Sitemap:** `sharing.sitemap.blog_section()` from one query of live versions (path, languages, `last_published_at`)
  plus the list pages with articles; the existing per-section paging splits it (FR-033).
- **Feed:** `GET /api/v1/blog/feed/?locale=` returns 50 items; the web renders RSS 2.0 in a route handler
  `app/feeds/blog/[locale]/route.ts` (`revalidate = 300`); `next.config` rewrites `/blog/feed.xml` and
  `/hi/blog/feed.xml` to it (the proxy skips paths with a dot). `<link rel="alternate" type="application/rss+xml">` on
  blog pages.

## R13 · Draft until the Owner publishes; links hide
- **Decision:** `blog.content.ensure_blog_pages()` (called by `setup_site` and `seed_cms`) creates `BlogIndexPage` en +
  hi as **drafts** when missing and never touches them afterwards (the 017 gallery pattern). `cms` reserves the slug
  `blog` for that page type. Header and Menu entries are **page links** (`seed_content.entry`), added by the nav
  upgrade only to a menu that lacks a blog link; page links to a non-live page are dropped by the API (existing rule),
  so the link appears when the Owner publishes. `blog.public` requires a live `BlogIndexPage` in the article's
  language tree (and, for the other language's URL, in the reader's), so a draft blog makes every article, list, feed,
  card and sitemap entry "not found" (FR-038).
- **Dev/CI:** `just seed-blog` publishes both blogs and the sample articles.

## R14 · Block #37 Article list and the home row
- **Decision:** `cms/blocks/article_list.py` (`/new-cms-block`): `source` (latest · category · tag · manual), `category`,
  `tag`, `articles` (page chooser limited to `ArticlePage`, max 6), `count` 3–6, `layout` (grid · list), heading and
  "More articles" link (computed to the matching list). Resolved on the server in the block serializer through
  `blog.public` (one query); renders nothing without cards. Server component using `ArticleCard`; no client code.
  Added to `PageBodyBlock` and `ArticleBodyBlock`. The default home composition (`seed_content.home_body`) gains "From
  the blog" (latest, 3) before the institute band; `setup_site` applies it only to never-saved homes (017 rule).

## R15 · Volume seeds and measurements
- **Decision:** `seed_blog --volume N` creates articles fast: one parent lock, treebeard paths computed in Python and
  `bulk_create` of `Page` + `ArticlePage` rows, revisions skipped, then `publish` flags and search rows in batches.
  `just blog-load` (dev/CI only) times the list API (page 1, page 400, a category page, an article) at 50 and 5,000
  articles and the blog routes' TTFB, written to `validation.md` (SC-002).
- **Lighthouse:** new CI legs `blog-en` (`/blog`), `blog-hi` (`/hi/blog`) and `article` (`/blog/how-to-study-maths`),
  all gating (2.0 s LCP, CLS 0.1), on the CI stack's normal seed (the volume seed is a local measurement: per-page
  cost does not depend on volume once paging is in the database).

## R16 · Performance of the article page
- Cover is the LCP image (`priority`, `sizes`, AVIF/WebP renditions 16:9). Table of contents is server markup (a
  `<details>` on phones, sticky aside on wide screens); `TocHighlighter` only marks the current heading. Likes,
  share, discussion, reader controls: the existing route-local islands. Lists: zero client components. No new shell
  code; the header link is data. Home JS unchanged.
