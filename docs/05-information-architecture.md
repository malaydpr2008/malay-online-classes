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
/institute                Offline programs (CMS + program cards) + enquiry form
/institute/programs/{p}   Program detail: batches, fees, timings, enquire / WhatsApp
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
- **Header:** logo · Courses (mega menu: subjects, formats, paths) · Answers · Institute ·
  Donate · search icon (command palette, `/` shortcut; as built in slice 010: a link to `/search` that opens as a
  dialog over the page, full screen on phones; `/search` is also a no-JS results page, `noindex`) · language toggle EN/हिं · theme toggle ·
  Sign in or avatar menu.
- **Mobile:** a bottom tab bar (Home, Courses, Answers, My Learning, Menu). This mirrors the
  future RN app, so users meet the same mental model.
- **Footer:** about, contact (WhatsApp click-to-chat, phone, map), social links, legal,
  newsletter opt-in, language.

## Home page (CMS default composition, light and fast)
1. Announcement bar (optional).
2. **Hero:** headline, subline, primary CTA "Browse free courses", secondary "Visit our
   institute". A lightweight gradient or illustration with no autoplay video. The LCP element is text.
3. Trust stats: learners, lessons, hours, years teaching (stats counter block).
4. "Continue learning" (client-only, shown when signed in).
5. Featured courses carousel → Subjects grid → Learning paths showcase.
6. Latest video answers.
7. Instructor spotlight → Testimonials.
8. Offline institute CTA (programs card + enquiry/WhatsApp).
9. Donation CTA (UPI card, compact).
10. FAQ.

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
- **Components:** shadcn/ui primitives, restyled with our tokens. Skeleton loaders everywhere.
  Empty states with illustrations.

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
