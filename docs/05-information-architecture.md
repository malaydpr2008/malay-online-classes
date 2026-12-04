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
/institute                Shreeji Tutorials, our partner institute (CMS page, see below)
/institute/programs/{p}   Program detail: batches, fees, timings, enquire / WhatsApp
/institute/gallery        Full galleries: institute, student work, films by Malay Dixit
/donate                   Goals & donation (CMS: UPI card, impact stats)
/donate/tell-us           "I donated" form (optional, anonymous; slice 009)
/about, /contact, /{any}  CMS standard pages
/legal/privacy|terms|refund|cookies
/auth/login|signup|verify|reset
/me                       Profile & settings (language, password, connected accounts, data export/delete)
/me/learning              My Learning
/me/questions             My questions (suggestions and their status)
/portal                   Student portal (offline students)
/staff                    Staff area (front desk, fees, attendance, reports)
/cms-admin                Wagtail admin
/sitemap.xml, /robots.txt, /manifest.webmanifest
```
Every public path also exists under `/hi/...`.

## Global navigation
- **Header:** logo · Courses (mega menu: subjects, formats, paths) · Answers · Shreeji Tutorials
  (the partner institute, `/institute`; owner, 2026-11-27) · Donate · search icon (command palette, `/` shortcut; as built in slice 010: a link to `/search` that opens as a
  dialog over the page, full screen on phones; `/search` is also a no-JS results page, `noindex`) · language toggle EN/हिं · theme toggle ·
  Sign in or avatar menu.
- **Mobile:** a bottom tab bar (Home, Courses, Answers, My Learning, Menu). This mirrors the
  future RN app, so users meet the same mental model. Shreeji Tutorials and Donate sit at the top of the Menu; a
  round WhatsApp button shows above the tab bar on `/institute` pages only.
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

**Dashboard (first screen), top to bottom:**
1. *Getting started* (Super Admin, Admin; while a required step is open): donation details, first subject, first
   video, first course, home page edited, and two optional steps (YouTube playlist, second staff member with 2FA).
   Each step is read from the site's data and links to where it is done. It can be hidden and brought back.
2. *Needs your attention*: one card per kind of waiting work the person may act on, with its count, linking to the
   queue filtered to the waiting items. "Everything is handled" when nothing waits.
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
| Donations | donation reports |
| Reports | Course analytics, Shares, Learners, Audit, and Wagtail's page reports |
| Settings | Site settings, Users and roles (opens `/admin/`), workflows, redirects, collections |

**Look:** the site's logo, navy side menu and readable navy-blue buttons and links (`workspace/branding.py`,
`static/workspace/workspace.css`); amber marks the things to act on. Light and dark, AA contrast (tested).
Staff screens are in English.

**Reports:** Course analytics lists each public course with Learners started, completed, completion rate and the
lesson after which most Learners stop (shown once 5 Learners started); a course opens its lesson-by-lesson funnel;
CSV download. Numbers count signed-in Learners and public lessons only.
