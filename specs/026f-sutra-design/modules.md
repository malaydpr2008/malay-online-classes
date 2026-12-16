# Sutra, module by module (Slice 026f)

**Started**: 2026-12-16, at the owner's ask: "we should keep refining our sutra-design by doing page by page research and
best possible ui designs for every module."

The first pass (PR #60) set the style and drew one or two screens per area. This file takes each module in turn: it lists
every page the module has today, what the research says, what Sutra does there, and which mockup screens show it. Each
module is reported to the owner as soon as it is drawn, and his changes go into it before the build. Docs and mockups only; nothing here is built.

Mockups: `mockups/index.html` (the published copy is the same file). Screen ids are given in brackets, so `#frame-search`
opens that screen.

## Order

The order puts first what every page shares, then what most visitors use, then staff screens.

| # | Module | Pages today (routes under `apps/web/src/app/[locale]/(site)/`, admin in `apps/api`) | Status |
| --- | --- | --- | --- |
| 1 | Site frame: header, menu, search, your menu, footer, phone tab bar | `SiteShell`, `Header`, `MenuSheet`, `AccountMenu`, `MobileTabBar`, `Footer`, `EditMark`, `search/` dialog and page | ✅ drawn (this file, §1) |
| 2 | Home | `[[...slug]]` home page and its blocks | ✅ drawn |
| 3 | Courses and learning | `courses/`, `courses/[course]`, lesson player, `subjects/[subject]`, `paths/`, `paths/[path]`, `masterclass/[course]` | ⬜ |
| 4 | Editing pages: page editor, block Look settings, block picker, saved blocks, preview | Wagtail page editor, `cms/blocks`, `/cms-preview`, `/cms-preview/saved-block` | ⬜ |
| 5 | Answers | `answers/`, `answers/[question]`, `answers/ask` | ⬜ |
| 6 | Read: Scriptures and Blog | 026e Gita pages (planned), `blog/` with article, category, tag and author lists | ⬜ |
| 7 | Sign-in and your account | `auth/*` (login, signup, verify, reset, error), `me/` (learning, questions, privacy, security, Telegram, welcome) | ⬜ |
| 8 | Shreeji Tutorials, public | `institute/[slug]`, register, apply, join, invite, for-institutes, `institute/my/[id]` | ⬜ |
| 9 | Shreeji Tutorials work area | `institute/work/[slug]/*`: today, students, registrations, batches, documents, records, courses, people, page, form, details | ⬜ |
| 10 | Admin lists and dashboard | Wagtail dashboard, page list, snippets: course setup, videos, YouTube sync, comments, suggested questions, Telegram, donations, reports, settings | ⬜ |
| 11 | Donate and certificate check | `donate/`, `donate/tell-us`, `check/`, `check/[code]` | ⬜ |

## 1. Site frame

Pages: every public page. Components today: `shell/Header.tsx`, `NavLinks`, `MenuSheet`, `AccountMenu`, `StaffLinks`,
`EditMark`, `LanguageToggle`, `ThemeToggle`, `MobileTabBar`, `Footer`, `search/client/SearchDialog.tsx`.

Mockup screens: [`#frame-header`], [`#frame-search`], [`#frame-account`], [`#menu`], [`#frame-footer`]. The footer and
tab bar on every other screen are the same ones.

### What the research says (R8 in research.md)

- Drop-down panels work well when they show a whole group at once in two dimensions, list each page once, keep search
  out of the panel and in view, and avoid flicker: open on click or after about half a second of hover, and stay open
  while the pointer travels to the panel (NN/g).
- Phones: a bottom bar of four or five labelled icons keeps the main places one tap away; a menu holds the rest, and
  labelling it "Menu" helps (NN/g).
- Search suggestions: show the typed words differently from the suggested part, make every suggestion lead to good
  results, show the scope plainly, and keep phone suggestions simple (NN/g).
- Footers: utility links (contact, privacy, terms) belong there on every site; repeat the main groups for long pages; do
  not fold the footer away on phones (NN/g).
- A sticky header must not cover the focused item (WCAG 2.2, 2.4.11); `scroll-padding-top` is the standard fix (W3C
  technique C43).

### What Sutra does

1. **Header** (`#frame-header`). 56 px on a computer, 52 px on a phone, sticky with a hairline and no shrink on scroll
   (no layout shift). Left to right: logo, the four groups (Learn, Read, Shreeji Tutorials, Donate), search field
   (260 px, with the `/` shortcut), language, your picture. Phone: logo, search button, your picture.
2. **Group panels**. A group is a disclosure button (WAI disclosure-navigation pattern): click, tap or Enter opens it, Esc
   closes it and returns focus, hover opens it after about 0.3 s and keeps it open on the way to the panel. The panel
   has two columns of pages with an icon and one-line hint (56 px rows), an "Everything in Learn" link to the group's own
   page, and one ink tile on the right for the likeliest next step (Continue learning when signed in; otherwise the
   newest course or verse of the day). Read and Shreeji Tutorials use the same panel with their own tile.
3. **Search** (`#frame-search`). One dialog on a computer (640 px wide, over a dimmed page), full screen on a phone.
   Before typing: recent searches as chips (kept on the device, with Clear) and three popular places. After typing:
   chips to narrow by kind (Everything, Courses, Lessons, Answers, Learning paths, Articles, Verses), results grouped by
   kind with three per group and "See all N", the typed words in bold, arrow keys to move, Enter to open, and a "See all
   13 results" link to the search page. English and Hindi are searched together. Verses join when 026e ships.
4. **Your menu** (`#frame-account`). Your picture opens a 330 px menu: name and email, My Learning, My questions,
   Profile, Sign-in and security, Privacy, Telegram; a "For staff" part (Shreeji Tutorials work, Admin, Edit this page)
   only for staff; the three settings; Sign out last as a full-width button. On a phone it opens as a bottom sheet.
   "Edit this page" is also a small pill at the bottom left for staff.
5. **Phone menu sheet** (`#menu`). You at the top, then Learn, Read, Shreeji Tutorials, Support us, staff links, settings.
   48 px rows with an icon; one level only.
6. **Settings, in one place each**. Language (English, हिन्दी), text size (three sizes, 026b FR-008) and light, dark or
   automatic appear in your menu, the phone sheet and the footer, always as switches, never as words.
7. **Footer** (`#frame-footer`). Brand line with WhatsApp, YouTube and Facebook; Learn; Read (with Donate); About (About
   us, Contact, Terms, Privacy policy); Shreeji Tutorials address with WhatsApp and Call; a bottom row with © and the
   three settings. About 260 px tall on a computer. Phone: links in two columns, brand and address full width, nothing
   folded.
8. **Phone tab bar**. Home, Courses, Scriptures, My Learning, Menu: 60 px tall plus the safe area, labels 13 px (026b
   FR-007). Until 026e ships, the Scriptures place shows Answers.
9. **Focus and skip link**. `scroll-padding-top: 72px` on the page so a focused item is never under the header; the skip
   link stays first.

### Changes from the first pass

- The Learn panel gets a fourth row (Subjects), a "see everything" link and a next-step tile.
- Search gets its empty state, kind chips and keyboard hints drawn.
- Your menu, the staff links and the Edit this page pill are drawn for the first time.
- The phone sheet gets you at the top and the staff links.
- The footer's settings become switches; social links are added.

### For the build

`Header`, `NavLinks` and `MenuSheet` follow 026b's groups; panels are `NavigationMenu` from shadcn/ui on our tokens
(ADR-0015). Search keeps `SearchDialog` and its API; the new parts are the empty state, the kind chips and highlighting.
Settings are one `SettingsControls` component used in three places. No new JavaScript on first load beyond the panel's
open state; the home JS budget (153,600 B) still applies.

## 2. Home

Screens: **Home, first visit** and **Home, signed in** (Public site).

### What the research says (R9 in research.md)

- A home page has to say who you are and what the site does in a glance, and show real examples of the content near the
  top, not only a slogan.
- Rotating carousels hide most of what they hold: few people look past the first slide, and slides that move by themselves
  are a problem on phones. Fixed rows of a few items do the same job and stay visible.
- A returning person wants to carry on where they stopped. The page should start from their own next step.

### What Sutra does

1. **Two homes from one page.** The same home page holds both sets of blocks. Each block's Look settings get a new
   **Show to** choice: Everyone, Signed-out visitors, Signed-in learners. The editor sees both sets, marked.
2. **First visit.** One ink tile (8 columns, two rows) holds the eyebrow, the promise, two buttons and the four numbers
   (courses, languages, answers, no fees). Beside it: **Pick a subject**, six coloured subject tiles with counts, and the
   **verse of the day**. Together they fill the first screen on a computer with things to click, not one big picture.
3. **No sliders.** Popular courses are one fixed row of four cards with "See all 42". Learning paths (three, with course
   counts) sit beside the three newest answers with their lengths.
4. **Below that, two pairs.** Shreeji Tutorials (saffron, with its two numbers and WhatsApp) beside the blog; questions
   beside Donate. The header shows **Sign in** instead of your initials.
5. **Signed in, no hero.** A greeting line with the streak, then **Continue learning**: the lesson's picture, title, place
   in the course, progress, Resume, Outline and what comes next. Beside it, **This week** (minutes a day) and **New for
   you** (for example, an answer to their own question).
6. **Then their own things.** In progress (three courses with bars, linking to My Learning) beside the verse; **Picked for
   you**, four cards from the subjects they study; then Shreeji Tutorials, the blog and Donate as three small tiles.
7. **Phones.** Same order in one column; the four numbers go two by two; the lesson picture sits above its text.
   The home page on a phone reaches the first courses after about two screens instead of four.

### Changes from the first pass

- The first pass had one home with a hero for everyone. It is now two sets of blocks on one page.
- Subjects and the verse move up beside the hero; learning paths and answers move up from further down.
- The signed-in home is new: Continue, This week, New for you, In progress and Picked for you.

### For the build

- `CommonOptionsBlock` gets `audience` (`all`, `guests`, `learners`) next to `visible_on`. The web app renders the
  page per request from the session cookie, so nothing jumps after load; the signed-out version stays cacheable.
- New blocks: `subject_picker`, `verse_of_day` (reads 026e when it exists, a fixed verse until then), `resume_lesson`,
  `week_activity`, `for_you` (newest answer to their question or a new lesson in their course), `in_progress`. Picked for
  you reuses `course_listing` with a "from my subjects" source.
- `continue_learning` already exists; `resume_lesson` replaces it on home and keeps its data call.
- The home JS budget (153,600 B) and LCP 2.0 s still hold: the hero has no picture, and the lesson picture is lazy below
  640 px.

