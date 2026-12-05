# Feature Specification: Blog (Slice 018)

**Feature Branch**: `018-blog`

**Created**: 2026-12-05

**Status**: Draft

**Input**: User description: "Slice 018 · Blog. Owner, 2026-12-05: 'a page which can work as my blog which may contain
thousands of articles', with many kinds of block designs; built before the Shreeji Tutorials gallery. Several staff
writers (Writer role, review before publishing), articles in English only, Hindi only or both, likes and comments on
articles, an Article list block for any page, search, sharing, RSS. Layout tools follow in slice 018a. Acceptance: with
5,000 seeded articles, `/blog` and an article page hold the CI budgets and a list page answers quickly; a Writer drafts
and submits, a Reviewer publishes, in en and hi (including a Hindi-only article); every new route passes /ui-review in
en/hi, light and dark. Constraints: see constitution I–IX." (see `docs/08-slice-roadmap.md` § 018,
`docs/05-information-architecture.md` § Blog, `docs/03-domain-model.md` § CMS, `docs/06-cms-blocks.md` (article block
set, block 37, article templates), `docs/04-roles-permissions.md` (Writer), `docs/02-course-structure.md` § 6)

## Clarifications

### Session 2026-12-05

- Q: When does the blog go public on the live site, and when does "Blog" appear in the header and Menu? → A: The
  deploy creates the blog (en + hi) as a **draft**; the Owner publishes it in the CMS when the first articles are
  ready. Every link to it is a page link that stays hidden while the blog is a draft (as `/institute` did). Writers
  can draft and submit articles meanwhile.
- Q: Does the home page show the latest articles by default? → A: Yes. The default home composition gains a "From
  the blog" Article list (3 latest); it renders nothing until the blog is live and has articles. A home page a person
  has saved is left alone.

## User Scenarios & Testing *(mandatory)*

Actors: **Reader** (a Visitor or a signed-in Learner, often on a phone, reading English or Hindi), **Writer** (staff
who write articles), **Reviewer** (Reviewer, Admin or Super Admin: approves and publishes), **Editor** (Content
Editor: manages categories, authors and the blog page), **Owner** (decides what the blog says and who writes).

### User Story 1 - A reader browses the blog and reads an article (Priority: P1)

A reader opens `/blog` from the header (or the phone Menu), sees a featured article and a grid of the latest
articles, moves through numbered pages of older ones, and opens an article. The article opens fast with its cover,
title, authors, date and reading time, and reads comfortably: a table of contents, a reading progress bar and a text
size control, in English or Hindi, light or dark. At the end they see the tags, share buttons, the author's box and
three related articles.

**Why this priority**: it is the blog. Every other story feeds or extends this one.

**Independent Test**: seed articles, open `/blog` and `/hi/blog` on a phone and a desktop, page through, open an
article, use the table of contents, the text size control and a related article.

**Acceptance Scenarios**:

1. **Given** published articles, **When** a reader opens `/blog`, **Then** they see the blog intro (if the editor
   wrote one), one featured article, category chips, popular tags and a grid of 12 article cards, newest first,
   with numbered pages below.
2. **Given** more than 12 articles, **When** the reader follows page 2 (or any number), **Then** the next 12 appear at
   an address of their own (`/blog/page/2`) that can be shared, reopened and indexed; asking for a page past the
   last one shows a "not found" page.
3. **Given** an article, **When** it opens, **Then** it shows the category, title, dek, authors (photo and name,
   linking to the author page), published date and, if changed later, the updated date (Indian time), the reading
   time in minutes, the cover image with its alt text, then the body.
4. **Given** an article with headings, **When** it is read on a desktop, **Then** a table of contents of its headings
   stays in view beside the text and marks where the reader is; on a phone it is a collapsible list above the body.
5. **Given** an article, **When** the reader scrolls, **Then** a progress bar shows how far they have read; **When**
   they change the text size, **Then** the body text changes size and the choice is remembered on that device (the
   same control as the lesson reader).
6. **Given** the end of an article, **Then** the reader sees its tags, the share bar, likes, an author box per author
   (photo, name, short bio, link to the author page) and three related articles; then the discussion.

---

### User Story 2 - A Writer drafts and submits, a Reviewer publishes (Priority: P1)

A Writer signs in to the staff workspace, starts a new article from a template (Tutorial / How-to, News, Story,
Photo essay, List), writes it with the article blocks, picks a category, tags and authors, previews it and submits
it for review. A Reviewer sees it waiting, reads the preview, asks for changes or approves and publishes it, now or at
a set date and time. The Writer cannot publish, and cannot open other writers' articles.

**Why this priority**: the owner wants several staff to write without risking what goes public.

**Independent Test**: grant a test user the Writer role, write and submit an article, check the Writer cannot publish
or edit someone else's article, then approve it as a Reviewer and see it on `/blog`.

**Acceptance Scenarios**:

1. **Given** a Writer, **When** they open the workspace, **Then** they can create articles in the blog and nothing
   else (no other pages, courses, settings or users), with the article blocks only.
2. **Given** a new article, **When** the Writer chooses a template, **Then** the body starts with that template's
   blocks, which they can change freely.
3. **Given** a Writer's draft, **When** they submit it, **Then** it enters the "Article review" workflow and appears in
   the Reviewer's waiting work (dashboard and menu counts); the Writer sees its status.
4. **Given** an article in review, **When** a Reviewer requests changes with a comment, **Then** the Writer sees the
   comment and can resubmit; **When** the Reviewer approves, **Then** the article is published (or scheduled).
5. **Given** an approved article with a go-live date in the future, **Then** it stays off the site until that time and
   appears on its own within a few minutes after it.
6. **Given** a Writer, **When** they edit their own article after it is live, **Then** the live version stays as it
   is until a Reviewer approves the change.
7. **Given** an article without a cover image alt text, a category or an author, **When** someone tries to submit or
   publish it, **Then** it is refused with a clear message saying what is missing.

---

### User Story 3 - Articles in English, Hindi or both (Priority: P2)

A writer can write an article in English only, in Hindi only, or in both (a translation of the other). Readers of
either language see every live article in the lists: in their own language when it exists, otherwise in its
original language with a small language badge. Opening a one-language article from the other language explains
that it is only available in its language.

**Why this priority**: many readers and some writers are Hindi-first; forcing English first would stop Hindi-only
writing (owner, 2026-12-05).

**Independent Test**: publish an English-only, a Hindi-only and a bilingual article; check `/blog` and `/hi/blog`, both
URLs of each article, the badges and the alternate-language links.

**Acceptance Scenarios**:

1. **Given** a Hindi-only article, **Then** it lives at `/hi/blog/{slug}` (a Latin slug) and appears on `/blog` with
   the badge "हिंदी", showing its Hindi title.
2. **Given** an English-only article, **Then** it appears on `/hi/blog` with the badge "English".
3. **Given** a one-language article, **When** a reader opens its URL in the other language, **Then** they see the
   article in its own language with a notice in the reader's language that it is only available in that language.
4. **Given** a bilingual article, **Then** each language shows its own version, without a badge, and both versions
   share one likes count and one discussion.
5. **Given** a one-language article, **Then** search engines are told only about the language that exists (no
   alternate-language link to a version that doesn't exist).

---

### User Story 4 - Browse by category, tag and author, and follow the blog (Priority: P2)

A reader taps a category chip, a tag or an author's name and gets the same paged list, filtered, with its own title
and description. Someone who follows blogs in a feed reader subscribes to the blog's feed in their language.

**Why this priority**: with thousands of articles, finding related reading needs more than the newest-first list.

**Independent Test**: open a category, a tag and an author page, page through them; read `/blog/feed.xml` and
`/hi/blog/feed.xml` in a feed reader.

**Acceptance Scenarios**:

1. **Given** a category, **When** the reader opens `/blog/category/{c}`, **Then** they see its name, description and
   its articles, 12 per page, numbered pages, newest first; the same for `/blog/tag/{t}`.
2. **Given** an author, **When** the reader opens `/blog/author/{a}`, **Then** they see the author's photo, name and
   bio and their articles, paged.
3. **Given** a category, tag or author with no live articles, **Then** its page says so with a link back to the blog
   (an empty state, not an error); one that doesn't exist is "not found".
4. **Given** the feeds, **Then** each lists the latest 50 live articles of that language (title, link, dek, date,
   authors, category) and is advertised on the blog pages.

---

### User Story 5 - Readers like and discuss articles (Priority: P2)

A signed-in reader likes an article and joins its discussion, exactly as on a lesson.

**Why this priority**: the owner wants articles to start conversations; the rules already exist (slice 006).

**Independent Test**: like an article, comment, reply, report a comment, and moderate it in the queue.

**Acceptance Scenarios**:

1. **Given** an article, **Then** the like count shows only from the site's like threshold (25), and a signed-in
   reader always sees their own like.
2. **Given** a signed-in reader, **When** they comment or reply, **Then** the slice 006 rules apply (plain text up to
   2,000 characters, edit window, rate limit, profanity hold, reports, moderation queue, pinned comment), and the
   article's authors who are linked to a staff account are told about new comments the way instructors are.
3. **Given** a Visitor, **Then** they can read the discussion and are asked to sign in to like or comment.

---

### User Story 6 - Articles appear across the site (Priority: P3)

Editors place an **Article list** block (latest, from a category or tag, or hand-picked; 3 to 6 cards; grid or list)
on any page, such as the home page. Articles show up in the site search, in the sitemap and as preview cards when a
link is shared.

**Why this priority**: it brings readers from the rest of the site to the blog, but the blog works without it.

**Independent Test**: add the block to the home page in each mode, search for an article's words, share an article
link in a preview checker, read the blog sitemap.

**Acceptance Scenarios**:

1. **Given** an Article list block, **When** it is set to latest, a category, a tag or hand-picked articles, **Then**
   it shows 3–6 article cards that look the same as the cards on `/blog`, with a "More articles" link.
2. **Given** a live article, **When** someone searches for words or the meaning of its content, **Then** it appears in
   the global search results, labelled as an article; unpublished articles never appear.
3. **Given** an article link shared in a chat app, **Then** the preview shows a card drawn for that article (title,
   category, authors) in its language, or the social image the editor uploaded.
4. **Given** the sitemap, **Then** it lists every live article and the blog list pages that have articles, with
   their last-changed dates.

---

### Edge Cases

- **Thousands of articles**: the 400th page of `/blog` opens as fast as the first; nothing on the site loads every
  article at once (lists, feeds, sitemaps, the Article list block, related articles).
- **Two featured articles**: the most recently published featured one is shown; with none featured, the newest
  article is.
- **An article with no headings**: no table of contents is shown (no empty box).
- **Renamed or moved slug**: the old URL redirects to the new one (as with lessons, ADR-0008).
- **Unpublished or deleted article**: its URL is "not found" (or redirects if renamed), it leaves the lists, search,
  feed and sitemap, and Article list blocks that hand-picked it simply show one card fewer.
- **Blog still a draft**: its pages, feeds and articles are "not found" for the public, links to it are hidden, and
  the home page's "From the blog" row is absent; staff previews still work.
- **Hand-picked list with fewer than 3 live articles**: the block shows what it has; with none, it renders nothing.
- **An author with no linked account**: shown normally; nobody is notified of comments.
- **An author profile removed while articles name it**: not allowed while live articles use it (the editor is told
  which ones).
- **Author or category name in Hindi missing**: the English name is shown.
- **A very long title or a Devanagari title**: cards and the article header wrap without overflow or clipping.
- **Scheduled article and caches**: it appears on the site within a few minutes after its go-live time without anyone
  republishing.
- **A Writer who loses the role**: their drafts stay, owned by them, for an Editor or Reviewer to take over.
- **Comment on a Hindi-only article**: the discussion belongs to the article whatever language it is read in.

## Requirements *(mandatory)*

### Functional Requirements

**Pages and lists**

- **FR-001**: The site MUST have a blog home at `/blog` (and `/hi/blog`) with an optional editor-written intro made of
  blocks, one featured article, category chips, the most-used tags, and a grid of the latest articles, 12 per page,
  newest first by publish date.
- **FR-002**: Lists MUST be paged with numbered pages at their own addresses (`/blog/page/N`,
  `/blog/category/{c}/page/N`, …; page 1 is the list's own address); each page MUST be reachable by a plain link, and
  pages past the last MUST be "not found". No infinite scroll.
- **FR-003**: The site MUST have list pages for a category (`/blog/category/{c}`), a tag (`/blog/tag/{t}`) and an author
  (`/blog/author/{a}`), each paged like FR-002, each with its own title, description and preview card; an author page
  also shows the author's photo, name and bio.
- **FR-004**: Every list MUST show only live articles (published, not expired, with a live blog) and MUST be filtered
  and paged where the articles are stored, never by loading all articles.
- **FR-005**: Every place that lists articles MUST use the one article card (cover, category, title, dek, authors,
  date, reading time, language badge when shown in another language).

**Article page**

- **FR-006**: An article page MUST show the category, title, dek, authors (photo, name, link to the author page),
  published date and updated date (when it changed after publishing) in Indian time, reading time in whole minutes
  (at least 1), and a 16:9 cover image with alt text, which is the page's main image.
- **FR-007**: Reading time MUST be computed by the system from the article's text whenever it is saved and MUST NOT be
  editable.
- **FR-008**: An article page MUST show a table of contents built from its headings (sticky beside the text on wide
  screens, collapsible above the body on phones), a reading progress bar and the reader's text-size control; when the
  article has no headings, no table of contents is shown.
- **FR-009**: After the body an article page MUST show its tags, the share bar, likes, an author box per author, three
  related articles (closest by topic, category and tags; live only; never the article itself) and the discussion.
- **FR-010**: Article bodies MUST be built only from the article block set: Rich text, Callout, Code, Math, Table,
  Tabs, Image, Video embed, Quote, Download list, Accordion, Heading + intro, Image + text split, Gallery, Columns,
  Divider, CTA banner, Course carousel, Article list and UPI donation card.
- **FR-011**: Renaming or moving an article MUST keep its old address working by redirecting to the new one.

**Languages**

- **FR-012**: An article MUST be creatable in English only, Hindi only, or in both, where the second language is a
  translation of the first; a Hindi-only article lives at `/hi/blog/{slug}` with a Latin slug.
- **FR-013**: Every list (blog, category, tag, author, Article list block, related articles) MUST include every live
  article in both languages: in the reader's language when that version is live, otherwise in its original language
  with a language badge ("हिंदी" or "English").
- **FR-014**: Opening a one-language article at the other language's address MUST show the article with a notice, in
  the reader's language, that it is available only in its language.
- **FR-015**: Alternate-language links for search engines MUST be given only when both language versions are live.
- **FR-016**: Language versions of one article MUST share one identity: one likes count, one discussion, one entry in
  search per language and one place in lists.
- **FR-017**: Categories and author bios MUST be translatable; when the Hindi text is missing, the English text is
  shown.

**Writing and review**

- **FR-018**: There MUST be a Writer role that can create articles in the blog, edit and preview its own articles, and
  submit them for review, upload images and documents for them and choose existing images, documents and videos, and
  can do nothing else in the staff workspace (no other pages, snippets except choosing categories, tags and authors,
  settings, users, reports or moderation). Staff 2FA rules apply.
- **FR-019**: Publishing an article MUST go through an "Article review" workflow: Reviewer, Admin and Super Admin can
  approve (publish), request changes with a comment, or publish directly; Content Editors can create and edit articles
  and submit them but not publish.
- **FR-020**: A change to a live article made by a Writer MUST NOT reach the site until it is approved.
- **FR-021**: Articles waiting for review MUST appear in the workspace's waiting work (dashboard and menu counts) for
  people who can approve them.
- **FR-022**: Publishing MUST be schedulable: an approved article with a future go-live time appears on the site, in
  lists, search, feeds and the sitemap, within 5 minutes after that time without anyone republishing.
- **FR-023**: A new article MUST be able to start from a template (Tutorial / How-to, News, Story, Photo essay, List)
  that fills the body with that template's blocks; the Writer's own author profile, when one is linked to their
  account, MUST be pre-selected.
- **FR-024**: An article MUST NOT be submitted or published without a title, dek, cover image with alt text, category
  and at least one author.
- **FR-025**: Editors MUST be able to manage categories (name, slug, description, order) and author profiles (name,
  slug, photo, short bio, optional link to a staff account and to an instructor); an author profile or category used
  by a live article MUST NOT be deletable.
- **FR-026**: An article MAY be marked featured by an Editor or Reviewer; the blog home shows the most recently
  published featured article, or the newest article when none is featured.

**Readers' engagement**

- **FR-027**: Articles MUST support likes and comments with the existing rules (like threshold, signed-in comments,
  edit window, rate limit, profanity hold, reports, the moderation queue, pinning), as a new kind of target.
- **FR-028**: Authors linked to a staff account MUST receive the same new-comment email instructors receive for their
  courses; authors without a linked account are not contacted.
- **FR-029**: Public responses MUST NOT expose an author's linked account, email or any staff detail: only the profile's
  name, photo, bio and slug. Commenters keep their short public names.

**Across the site**

- **FR-030**: There MUST be an Article list block (#37) usable on any page that can hold blocks (including the home page
  and the blog intro and article bodies): source latest, category, tag or hand-picked; 3–6 cards; grid or list layout;
  optional heading and a "More articles" link to the matching list.
- **FR-031**: Live articles MUST be found by the global search (word and meaning matches, both languages), shown as
  articles, and must follow the public rules (never unpublished or scheduled ones).
- **FR-032**: Every article MUST have a preview card for sharing, drawn by the system in the article's language, unless
  the editor uploaded a social image; the blog home and list pages MUST have preview cards too.
- **FR-033**: The sitemap MUST include a blog section listing every live article (with its last change) and the list
  pages that have articles, without loading all articles at once.
- **FR-034**: Each language MUST have an RSS feed of its latest 50 live articles (`/blog/feed.xml`, `/hi/blog/feed.xml`),
  advertised on the blog pages.
- **FR-035**: The header MUST show "Blog" after "Answers"; on phones Blog MUST be a Menu item, not a tab. Both come
  from the editable navigation as page links to the blog, which are hidden while the blog is not live; the fallback
  navigation never lists the blog.
- **FR-036**: All new interface text MUST exist in English and Hindi.

**Seeds and scale**

- **FR-037**: A seed command (`just seed-blog`, dev/CI only, refused in production) MUST create the blog in both
  languages, categories, authors (one linked to a test Writer), articles that are English-only, Hindi-only and
  bilingual, a featured and a scheduled article, and an option to add thousands of articles for timing.
- **FR-038**: Production MUST get the blog page itself (empty, both languages, **as a draft**) through the site setup
  that every deploy runs, without demo articles; the setup MUST never publish, unpublish or change it afterwards. The
  Owner publishes it in the CMS. While the blog is a draft, no blog address, list, feed, sitemap entry, search result
  or Article list card is public.
- **FR-039**: The default home composition MUST include a "From the blog" Article list (3 latest) that renders nothing
  while the blog is not live or has no live articles; the site setup applies it only to a home page no person has
  saved (the slice 017 rule).

### Key Entities

- **Blog**: the blog's home page, one per language, with an optional intro of blocks; parent of every article.
- **Article**: a page in the blog: title, slug, dek, cover image, body of article blocks, category, tags, ordered
  authors, featured flag, optional social image, derived reading time, publish and update dates, language versions.
- **Category**: a translatable topic (name, slug, description, order); each article has exactly one.
- **Tag**: a label shared with courses (if it fits; decided in the plan); an article has any number.
- **Author**: a public profile (name, slug, photo, translatable short bio), optionally linked to a staff account and to
  an instructor; an article has one or more, in order.
- **Article review workflow**: the review step articles pass through before going live.
- **Writer**: a staff role limited to its own articles in the blog.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With 5,000 published articles, `/blog`, its 400th page, a category page and an article page each show
  their main content within the site's speed budget on a throttled phone connection (largest image or text within
  2.0 s, layout shift ≤ 0.1), and the blog pages stay within the home page's JavaScript budget.
- **SC-002**: With 5,000 articles, opening any list page or the next page of a list takes no longer than with 50
  articles (within 20 %), measured on the server.
- **SC-003**: A Writer with no training writes and submits a short article from a template in under 15 minutes, and a
  Reviewer approves it in under 2 minutes; the article is on `/blog` immediately after approval.
- **SC-004**: An English-only, a Hindi-only and a bilingual article each appear correctly in both languages' lists,
  with the right badge and notice, and no alternate-language link points at a missing version.
- **SC-005**: Every new route passes the UI review in English and Hindi, light and dark, with no accessibility
  violations found by the automated check.
- **SC-006**: A scheduled article appears on the site within 5 minutes of its go-live time.
- **SC-007**: A Writer cannot publish, cannot open another writer's article and cannot reach any other admin area
  (every attempt refused).

## Assumptions

- The blog lives at `/blog`; "Blog" / "ब्लॉग" is the label in both languages.
- Reading time counts the words of the article's text blocks at about 200 words per minute in English and 150 in
  Hindi (the lesson reader's rates); videos and images don't add time.
- The reading progress bar is a progressive enhancement: browsers without scroll-driven CSS animations show no bar;
  nothing else changes.
- The "updated" date shows only when the article was republished more than a day after it was first published.
- Pages of 12 articles; the blog home shows up to 12 category chips and the 10 most-used tags.
- Related articles prefer the same category and tags, then meaning; they never include the current article.
- Slugs are Latin letters, digits and hyphens in both languages (as elsewhere on the site).
- Bilingual articles use the existing translation workflow; one-language articles are created directly in that
  language's blog.
- The like threshold, comment rules, moderation queue and new-comment email are the existing ones (slice 006), reused.
- The "Article review" workflow has one approval step (Reviewer, Admin, Super Admin).
- Production starts with an empty draft blog in both languages; writers add articles, and the Owner publishes the
  blog when it is ready (Clarifications 2026-12-05).
- Article series, newsletters and email digests, members-only articles, comments with links and the editor layout
  tools (slice 018a) are out of scope.
- The decision that one-language articles may exist is recorded as ADR-0016 during planning.
