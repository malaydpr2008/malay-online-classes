# 05 · Information Architecture & Page Design

## Sitemap
```
/                         Home (CMS)
/courses                  Catalog (all formats)
/courses/{c}              Course landing
/courses/{c}/{l}          Lesson player
/masterclass/{c}          Masterclass page
/paths, /paths/{p}        Learning paths
/subjects/{s}             Subject landing (catalog pre-filtered + CMS intro)
/answers, /answers/{q}    Video Q&A
/answers/ask              Suggest a question (signed in)
/blog                     Blog home: featured article, latest articles, categories (slice 018)
/blog/{a}                 Article
/blog/category/{c}        Articles in a category (also /blog/tag/{t}, /blog/author/{a})
/blog/feed.xml            RSS feed of the latest articles (per language)
/institute                Shreeji Tutorials, our partner institute (CMS page, see below)
/institute/programs/{p}   Program detail: batches, fees, timings, enquire / WhatsApp
/institute/gallery        Full galleries: institute, student work, films by Malay Dixit
/donate                   Goals & donation (CMS: UPI card, impact stats)
/donate/tell-us           "I donated" form (optional, anonymous; slice 009)
/about, /contact, /{any}  CMS standard pages
/legal/privacy|terms|refund|cookies
/auth/login|signup|verify|reset
/me                       Profile & settings (language, password, connected accounts, data export/delete);
                          gains "More about you" (optional questions, bio) in slice 019
/me/welcome               Phone number only, from the welcome card once signed up (slice 019, docs/10 §4)
/me/telegram              Connect Telegram (slice 020), your groups (slice 021)
/me/learning              My Learning
/me/questions             My questions (suggestions and their status)
/institute                Shreeji Tutorials (CMS page); its door (slice 026c): Register (while the brand's own centre
                          takes registrations), I have a joining slip, My Shreeji Tutorials
/institute/register       The form of Shreeji Tutorials' own centre (026c; 404 while it has none or it is closed)
/institute/for-institutes What Shreeji Tutorials offers institutes (slice 024; `noindex` until slice 031)
/institute/work           My Shreeji Tutorials: my institutes, students and applications (024); one open institute and
                          no children opens it straight away unless ?list (026a); /institute/apply,
                          /institute/apply/{slug}, /institute/invite/{token}, /institute/my/{id} (correct a
                          registration), /institute/join, /institute/join/{code} (the slip)
/institute/work/{slug}    Inside an institute: overview, /people, /details, /records, /courses, /registrations,
                          /students, /form, /page, /documents (+ /new, /settings, /{id}), /today, /batches/{id}
/institute/{slug}         A CMS page under /institute (the gallery) first; else an institute's public page with its
                          registration form (025; `noindex` until 031); the brand's own centre answers 308 → /institute
                          ↳ Old addresses (/setu…, /vidya-setu, /institutes/{slug}) answer one 308 in the web proxy
                            (`lib/setu-redirect.ts`, query kept). Names under /institute are one set: service words
                            (`setu/addresses.py` RESERVED), institute addresses and CMS child pages never collide
                            (`setu_check_names`). ADR-0021 (later): /institute/gallery/{slug} sub-galleries.
/check, /check/{code}     Is this paper real? (slice 026; public, no names)
/portal                   Student portal (offline students)
/staff                    Staff area (front desk, fees, attendance, reports)
/cms-admin                Wagtail admin
/sitemap.xml, /robots.txt, /manifest.webmanifest
```
Every public path also exists under `/hi/...`.

## Global navigation
- **Header (slice 026b):** logo · the CMS menu in groups: **Learn** (Courses, Learning paths once one is published,
  Answers) and **Read** (Scriptures from 026e, Blog), each a button with a small `popover` panel of links; other links
  (Shreeji Tutorials, Donate) stay plain, in CMS order. A group left with one link is a plain link; sections with
  nothing public (paths, answers, blog; never Courses) leave the menus (`SiteChrome.sections`, `config/nav.ts`
  `groupNav`). **No site-wide subheader**: sections with pages of their own (Shreeji Tutorials, Scriptures) get a
  section bar under the header. Then the search icon (command palette, `/` shortcut; a link to `/search` that opens as
  a dialog, full screen on phones; `/search` is also a no-JS results page, `noindex`) · language toggle EN/हिं ·
  **Display** (text size Normal/Large/Larger and theme, with words) · Sign in or avatar menu.
- **Mobile:** a bottom tab bar (Home, Courses, Answers while answers exist, My Learning, Menu; labels 13 px). This
  mirrors the future RN app. The Menu has headed lists (Learn, Read, Shreeji Tutorials, Support us, More), then
  Settings (language, text size, theme). A round WhatsApp button shows above the tab bar on `/institute` pages only.
- **Text size** is site-wide: `moc-text-size` in localStorage → `<html data-text-size>` before first paint (shell
  script); the root font size grows, so all rem-based text grows. The lesson reader keeps its own steps on top.
- **Footer:** about, contact (WhatsApp click-to-chat, phone, map), social links, legal,
  newsletter opt-in, language.

## Home page (CMS default composition, light and fast)
The site stays **Malay Online Classes** (name, domain, logo). The home page is about the free courses and
introduces our partner institute, **Shreeji Tutorials** (`docs/07-institute.md`), in one band; the full
story lives on `/institute` (owner, 2026-11-27; slice 016).
1. Announcement bar (optional; also announces Shreeji Tutorials admissions, demo classes and workshops).
2. **Hero:** headline, subline, primary CTA "Browse free courses", secondary "Visit Shreeji
   Tutorials". A lightweight gradient or illustration with no autoplay video. The LCP element is text.
3. Trust stats: learners, lessons, hours, years teaching (stats counter block).
4. "Continue learning" (client-only, shown when signed in).
5. Featured courses carousel.
6. **Shreeji Tutorials band** (`accent` theme): "Our partner institute", name (text wordmark until the logo
   arrives), one line on what is taught in Dungarpur, "New batches from April 2027", three numbers (25 years of
   teaching · over 1,000 students · 100% results), two teacher cards (Padmja Dixit, Malay Dixit), buttons
   "See Shreeji Tutorials" (main) and "WhatsApp us" (outline). Composed from blocks 3, 5, 9 and 23; a dedicated
   block only if the design needs one.
7. Subjects grid → Learning paths showcase.
8. Latest video answers.
9. Testimonials (the instructor spotlight is left out: the band already shows the two teachers; slice 016 R10).
10. **Support us:** a slim donation strip (UPI card, `compact`): one line, a "Donate with UPI" button, a small QR on
    desktop only, no taller than a row of course cards. Donations stay visible but small: header and footer
    links, this strip, and one line at the end of a course ("Liked this course? Support free classes"). Never a
    pop-up, and not on `/institute` beyond the shared footer link.
11. FAQ.

## Shreeji Tutorials page (`/institute`, slice 017)
A CMS page (served by the catch-all CMS route until slice 011 adds program routes). Sections, in order:
1. **Hero:** "Our partner institute", name and logo, "Dungarpur, Rajasthan", what is taught, "New batches from
   April 2027", buttons "WhatsApp us" and "Call".
2. **Achievements:** 25 years of teaching · over 1,000 students · 100% results; later a results timeline by year
   (block 11).
3. **Teachers:** Padmja Dixit (English) and Malay Dixit (art, animation, game development), block 9.
4. **Programs:** five cards in two groups, English and Art, Animation and Game Development (`docs/07-institute.md`);
   CMS content first, block 26 with live data once slice 011 lands.
5. **Results and testimonials** (block 10).
6. **Galleries** (block 36, from the `/institute/gallery` page; hidden until that page is published with photos):
   tabs for Institute, Student work (filter by program) and Films by Malay Dixit (a showcase, not a
   class; plays on tap). "See full gallery" → `/institute/gallery`.
7. **Upcoming:** April 2027 batches; demo classes and workshops once announced.
8. **FAQ** (block 20).
9. **Visit us** (block 28): address, hours, WhatsApp, Call and "Get directions", a link that opens Google Maps (no map
   is embedded: owner, 2026-12-04).

Sections with no real content yet (photos, testimonials, results by year) stay hidden; no placeholders. Contact
details (WhatsApp, address, hours) are entered once in the "Partner institute" record (admin Settings menu, translated; slice 016).

Performance rules: no third-party scripts above the fold, images are AVIF/WebP with `sizes`,
carousels use CSS scroll-snap rather than a JS library, and below-the-fold sections are lazy-loaded.

## Blog (`/blog`, slice 018; owner, 2026-12-05)
Articles by staff writers: study tips, explainers, platform and institute news, art and film notes. It must stay fast
and easy to browse with **thousands of articles**, in English and Hindi. Built before the Shreeji Tutorials gallery.

**Pages**
- **`/blog`**: an editable intro (CMS blocks, optional), one featured article (large card), then the latest
  articles as a card grid with numbered pagination (`/blog/page/N`, 12 per page; no infinite scroll, so every page is a
  real link a search engine and a parent can reopen). Category chips and popular tags sit above the grid.
- **`/blog/category/{c}`, `/blog/tag/{t}`, `/blog/author/{a}`**: the same list, filtered, each with its own title,
  description and preview card. The author page shows the author's photo and short bio.
- **`/blog/{a}`, the article:** category · title · dek (one-line standfirst) · author (photo, name, links to the
  author page) · published and updated dates (IST) · reading time (computed on the server) · cover image (16:9,
  alt text required; the page's LCP image). The body uses the article block set (`06-cms-blocks.md`) with the lesson
  reader's comforts: a table of contents from the headings (sticky on desktop, collapsible on phones), a reading
  progress bar and the text-size control. After the body: tags, share bar, likes, author box, three related
  articles, then the discussion.
- **`/blog/feed.xml`** (and `/hi/blog/feed.xml`): RSS of the latest 50 articles of that blog, as its list pages show them: an article missing in that language comes in the other language (owner, 2026-12-08).
- Articles join global search (`search.engine`, a new kind `article`), the sitemaps (`/sitemaps/blog.xml`) and the
  API-drawn preview cards (kind `article`, unless the editor uploaded a social image).

**Languages (owner, 2026-12-05).** An article may be written in **English only, Hindi only, or both**. This is a
deliberate exception to "paths follow the English page tree": a Hindi-only article is created directly in the Hindi
blog and lives at `/hi/blog/{a}` (Latin slug). Every list shows every live article, in the reader's language when
that version exists, otherwise in its original language with a small language badge (`हिंदी` / `English`). Opening
the other language's URL of a one-language article shows the article with a notice, as the English fallback does
today. hreflang only where both versions exist. The slice records the decision as an ADR.

**Languages for every kind (owner, 2026-12-08, slice 018d, ADR-0017).** "We can not afford to lose content for this
dual language issue." The article rule now holds for **pages, courses, lessons, subjects, learning paths and
Questions**: content may exist in English only, Hindi only or both, and is public for readers of both languages.
- **Lists** show each item once: the reader's version when it is live, otherwise the other one with a small badge
  (`हिंदी` / `English`) and `lang` on the card.
- **Pages** shown in the other language carry the notice "This page is only in Hindi/English" and `lang` on the
  content; hreflang and sitemap entries list only the languages that exist.
- **Addresses** follow the item, not the English tree: `/x` and `/hi/x` are the same item; a Hindi-only item's
  address is its Hindi slug. Two different items can't share an address across the trees (the admin refuses the
  slug); an English version published later under another slug redirects the old address.
- **Courses** may mix: a lesson written only in Hindi appears in its place in the English curriculum, with the badge.
- **Preview**: the admin preview draws every page type in its own layout (course, lesson, Question, article, the
  catalog and Answers sections), without likes, discussion, progress or sharing.

**Writers and review (owner, 2026-12-05).** Several staff write. A new **Writer** role writes and edits its own
articles in the blog only and submits them for review; Reviewer, Admin and Super Admin publish (a Wagtail workflow,
"Article review"). Publishing can be scheduled (go-live date). An **Author** profile (name, photo, short bio in en/hi)
is shown on articles; it may be linked to a Writer's account or to an Instructor, or stand alone for a guest
author whose article staff enter. An article can have more than one author.

**Readers (owner, 2026-12-05).** Likes and comments as on lessons (slice 006 rules, a new engagement kind
`article`): the count shows from 25 likes, comments need a signed-in account and pass the same moderation queue.

**Articles elsewhere.** Block #37 **Article list** (latest · category · tag · hand-picked; 3–6 cards) places
articles on any page, for example the home page. One `ArticleCard` is used everywhere articles are listed (as
`CourseCard` is for courses).

**Scale and speed.** Lists read a paginated API filtered in the database (indexes on locale, live and publish date);
nothing loads "all articles". Article and list pages are server-rendered and cached (ISR, generated on first visit,
not at build), so 5,000 articles build as fast as 5. Lists and the article body ship no client JavaScript; the
reader controls, likes and discussion are route-local islands (discussion loads in the browser, ADR-0011). Home JS,
LCP and CLS budgets apply to `/blog` and the article page as they do to the home page.

**Out of the first blog slice:** article series ("Part 2 of 5"), newsletter and email digests, members-only
articles, comments with links. The layout tools (section/grid block, saved blocks, more button and card styles)
follow in slice 018a and then work on every page, the blog included.

## Visual language (premium, calm, readable)
- **Palette:** deep ink navy (`#0B1B3F`) base, warm saffron accent (`#F59E0B`) for CTAs, emerald
  for success and progress, neutral slate greys. A dark mode is included. Final tokens are
  defined in slice 0.
- **Type:** Inter (Latin) + Noto Sans Devanagari (Hindi). Fluid type scale. Body text 17–18 px.
- **Shape:** 16 px radius cards, soft layered shadows, generous whitespace, 8 px grid.
- **Motion:** subtle 150–250 ms transitions, off under `prefers-reduced-motion`.
- **Imagery:** consistent 16:9 covers with a template (subject colour band + title) generated
  automatically when no cover is uploaded.
- **Components (slice 016a, ADR-0015):** shadcn/ui-style components copied into `apps/web/src/components/ui/`
  and restyled with our tokens, with no runtime dependency (no `cva`/`tailwind-merge`: `ui/cn.ts` only joins).
  Display components are server-rendered and usable in blocks and the shell; interactive needs use native HTML first
  (`<dialog>`, `popover`, `<details>`, the shell script's tabs); Radix is allowed only in `ui/client/`, route-local.
  The whole kit, in every variant and state, is on `/dev/ui` (dev and CI builds only).
- **States:** skeletons sized like their content (`ui/skeleton`), empty states with one of seven original line
  drawings in the site colours (`ui/illustrations`), a static bilingual 404 and a static 502/503/504 page in the same
  look.

## Sharing UX
- Share sheet: WhatsApp (`https://wa.me/?text=`), Facebook (`sharer.php`), Copy link, and the
  native Web Share API on mobile.
- The share text template is localized: "{title} — free course by Malay Online Classes {url}".
- Every shared URL gets `utm_source=whatsapp|facebook|copy|native&utm_medium=share&utm_campaign={content}`
  (`{content}` = the locale-less path).
- OG images (1200×630) are generated per course, lesson, question and page with the brand frame,
  title, format badge and subject colour. As built in slice 008 (research R1): the API draws them with
  Pillow + Raqm, because `next/og` cannot shape Devanagari; an uploaded CMS social image wins.
- The Share button is on course, masterclass, lesson, path and Question pages only. WhatsApp and
  Facebook are plain links (no JavaScript); a small route-local island adds the device share sheet,
  Copy link, "Start at mm:ss" and anonymous share counting (Shares report in the CMS admin).

## Staff workspace (slice 015)
`/cms-admin/` is the one place staff work. The second admin, `/admin/`, is only for users and roles.

**Way in from the website (slice 018b, built; owner, 2026-12-06):** staff had to type `/cms-admin/` by hand.
- The avatar menu shows **Admin workspace** (opens `/cms-admin/`) to people who may open the admin. The header's
  session check (`/api/v1/me/session/`) sends `can_admin` (Wagtail's `access_admin` permission: Admin, Content
  Editor, Reviewer, Writer); visitors and Learners see no change and send no extra request.
- Every page the website draws from one admin page (pages, the catalog, courses, masterclasses, lessons, the answers
  list, Questions, the blog, articles, donate) shows a floating **Edit this page** pill, bottom left (clear of the
  institute's WhatsApp button), opening that page's editor (`/cms-admin/pages/{id}/edit/`) for the version being
  read, **only when this person may edit that page** (`GET /api/v1/me/pages/{id}/edit-link/`, 404 otherwise).
  Chapters have no page of their own on the website. Wagtail's own userbar can't do this here: the site is drawn
  by Next.js, not Wagtail.
- Both are server HTML (`components/shell/StaffLinks`, `EditMark`) revealed by the shell script from
  `window.mocSession`, not the JS budget; public pages stay ISR: the page only carries its id in a data attribute.
  The links are a convenience: `/cms-admin/` still demands the staff 2FA policy.

**Everyday comfort (admin review, 2026-12-06; slices 018b and 018c):** from reading the admin set-up, the frictions below were
found. Each removes typing or guessing; none changes a rule.
- *(018b, built)* **Hindi titles get a slug on their own.** Slugs must be English letters (FR-012), but Wagtail turns a Hindi title
  into a Devanagari slug that is then refused, so writers type one by hand (articles, pages, courses, lessons,
  Questions). An empty or Devanagari slug is filled with a readable transliteration of the title
  ("पढ़ने की आदत" → `padhne-ki-aadat`, `core/transliterate.py`, `core/slugs.py`); the writer can still change it.
- *(018b, built)* **Snippet slugs follow the name** (Author, Category, Tag, Subject, Learning path) while the slug is still empty, as
  page slugs follow the title.
- *(018b, built)* **Every page type says what it is for** in "Add child page" (`page_description` on every page type), e.g.
  "Standard page: About, Contact, any free page built from blocks".
- *(018c, built)* **New pages can start from a template.** A new standard page offers "Start from": About, Contact,
  Subject landing, Campaign / landing (`cms/starters.py`, compositions in `docs/06-cms-blocks.md`). The chosen layout
  fills an empty body once, with placeholder text in the page's language; nothing is stored and editing never offers it.
- *(018c, built)* **Every list can be searched** by name (part of it, any case, English or Hindi); Footers are the one
  exception (one per language). Announcements also filter by *Shows*: showing now / scheduled / ended, and by level;
  Saved blocks search their purpose too ("footer" finds footer blocks); translatable lists filter by language.
  A test fails when a new list has no search.
- *(018c, built)* **Hindi to update** (attention kind, Reports → Hindi to update): Hindi pages and Saved blocks whose
  English version **a person** published after the Hindi was last published (YouTube sync changes don't count). Each
  row links to edit the Hindi and open the English, and has **Up to date** for English changes that need no Hindi
  change (a typo, a photo): it takes the row off until the English is published again and shows in the Hindi page's
  history. Saving a Hindi draft keeps the row. Admins and Content Editors (`workspace.update_hindi`), limited to the
  Hindi pages they may edit.
- *(018c, built)* **Quick actions on the dashboard**, each shown only when the person passes its form's own check:
  New article (English), New article (Hindi), New page, New course, Upload video, Add YouTube video. Admins and
  Content Editors see all six, Writers the two article actions, Reviewers none.

Already there, so in neither slice: autosave and live preview while editing (Wagtail 8.1 defaults), editor
comments on pages, scheduled publishing, article templates, the attention counts.

**Dashboard (first screen), top to bottom:**
0. *Quick actions* (slice 018c): the forms this person may open, one click each; nothing when none.
1. *Getting started* (Super Admin, Admin; while a required step is open): donation details, first subject, first
   video, first course, home page edited, and two optional steps (YouTube playlist, second staff member with 2FA).
   Each step is read from the site's data and links to where it is done. It can be hidden and brought back.
2. *Needs your attention*: one card per kind of waiting work the person may act on, with its count, linking to the
   queue filtered to the waiting items. "Everything is handled" when nothing waits. Slice 018c adds *Hindi to update*.
3. *How the site is doing* (Super Admin, Admin): new learners, active learners, lesson completions with the change
   against the period before, and the five most active courses. Period 7 / 30 / 90 days, remembered per person.
4. Wagtail's own panels: content awaiting the person's review, their submissions, recent edits, locked pages.

**Menu, grouped by job** (`workspace/menu.py`; a role sees only the groups it can use):

| Group | Items |
|---|---|
| Dashboard | the first screen |
| Pages | the page tree (pages, courses, chapters, lessons, Questions) |
| Content | Images, Documents, Menus, footer and more (navigation, footer, testimonials, announcements) |
| Courses | Subjects, Tags, Instructors, Learning paths, Videos, YouTube sync |
| Community | Comments to review, Suggested questions (each with its count) |
| Telegram (slices 021 to 023) | Posts, Messages to members, Events, Saved texts, Automatic posts, Chats, Join requests (`docs/10-profile-and-telegram.md` §7) |
| Donations | donation reports |
| Shreeji Tutorials (slice 024; formerly Vidya Setu) | Institutes that applied, all institutes, who may open one, the brand's own centre (Super Admin only) |
| Reports | Course analytics, Shares, Learners, Audit, and Wagtail's page reports |
| Settings | Site settings, Users and roles (opens `/admin/`), workflows, redirects, collections |

**Look:** the site's logo, navy side menu and readable navy-blue buttons and links (`workspace/branding.py`,
`static/workspace/workspace.css`); amber marks the things to act on. Light and dark, AA contrast (tested).
Staff screens are in English.

**Reports:** Course analytics lists each public course with Learners started, completed, completion rate and the
lesson after which most Learners stop (shown once 5 Learners started); a course opens its lesson-by-lesson funnel;
CSV download. Numbers count signed-in Learners and public lessons only.
