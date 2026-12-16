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
| 3 | Courses and learning | `courses/`, `courses/[course]`, lesson player, `subjects/[subject]`, `paths/`, `paths/[path]`, `masterclass/[course]` | ✅ drawn |
| 4 | Editing pages: page editor, block Look settings, block picker, saved blocks, preview | Wagtail page editor, `cms/blocks`, `/cms-preview`, `/cms-preview/saved-block` | ✅ drawn |
| 5 | Answers | `answers/`, `answers/[question]`, `answers/ask` | ✅ drawn |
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

## 3. Courses and learning

Screens: **Courses catalog**, **Catalog filters (tray)**, **Learning path**, **Course page** and **Lesson player**
(Public site). My Learning moves to module 7 with the rest of your account.

### What the research says (R10 in research.md)

- Filters on a phone work best as a tray over the list, not a separate page, so people see what their choices do. The
  count of results stays in view, the button is labelled in words, and the list updates as they tick.
- Every list with filters needs an "applied filters" row: what is on, a quick way to remove each one, and why the list is
  this short. On phones it scrolls sideways.
- Course sites work when every course is built the same way, with clear headings and link text that makes sense alone,
  and when it is clear what to do next.
- A media player should offer captions with a visible button and a transcript, and let people restyle captions.

### What Sutra does

1. **Catalog.** A slim filter rail (Subject, Language, Format, Length), each choice with its count. Above the cards, the
   applied filters as chips with a cross, then Clear all and the result count. Cards gain length and, for a signed-in
   learner, a progress bar. A grid or list switch stays in the title bar.
2. **Filters on a phone.** One "Filters · 2" button opens a tray from the right; the cards stay faintly visible behind it.
   Show 16 courses and Clear all stay at the bottom of the tray, above the tab bar.
3. **Learning path (new page).** An ink summary tile (courses, lessons, total time, progress, Resume) beside the steps:
   numbered circles joined by a line, the current step in saffron with its progress, later steps marked Later.
4. **Course page.** Facts become one row of chips under the title (lessons, length, languages, captions, learners).
   Left: What you will learn (four ticks) and the chapters, each with a progress ring, count and time; lessons show
   their length and whether they have notes. Right, and staying in view: Continue with progress and time left, the
   teacher, and Ask a question. On a phone a slim bar above the tab bar holds Resume.
5. **Lesson player.** The player draws its own bar: play, time, track, speed, captions, full screen. Under the title,
   tabs for Notes, Transcript and Questions; text stays in a 68-character column. The outline rail shows each chapter's
   count and the current lesson highlighted; on a phone it is a Lessons button that opens a sheet. A bar at the bottom
   says what is next and has one button, Done, next lesson.

### Changes from the first pass

- The catalog's chip row becomes a counted filter rail plus applied-filter chips; the phone gets a proper tray.
- Learning path gets its own page.
- The course page gains the facts row, What you will learn, progress rings, notes markers and the phone Resume bar.
- The lesson player gains a drawn control bar, the Notes, Transcript and Questions tabs, and the Done, next lesson bar.

### For the build

- Filters come from the course list API as facets with counts; the page reads and writes them in the URL so a filtered
  list can be shared and the back button works. The tray is a shadcn `Sheet` from the right.
- Course and path pages use the existing course detail and path APIs; `what_you_learn` (a short list) and per-lesson
  `has_notes` are new fields on the course and lesson models.
- The player keeps the current video embed; captions come from the video's own track, and the Transcript tab reads a
  new optional `transcript` field on the lesson. Done, next lesson uses the existing progress API in `apps/api/learning`.
- A subject page (`subjects/[subject]`) is the catalog with that subject already ticked and a one-line intro; the
  paths list (`paths/`) uses the path step rows as cards; a masterclass course uses the course page as it is.
- The phone Resume bar and the lesson bar use `position: sticky`, not fixed, so they never cover the footer.


## 4. Editing pages

Screens (group **Editing pages**): **New page: start from a layout**, **Page editor**, **Look settings of a block**,
**Block picker**, **Saved blocks**, **Saved block: editing**, **Preview (/cms-preview)** and **Preview of a saved
block**. They replace the first pass's editor, picker and preview screens.

Pages today: the Wagtail page editor (Wagtail 8.1) with the starting layouts in `cms/starters.py` (Empty, About,
Contact, Subject landing, Campaign); the blocks in `cms/blocks/` with their shared options (`CommonOptionsBlock`: theme,
spacing, width, anchor, visible on); saved blocks (`SavedBlock` snippet with drafts, review, locking and translations);
the website's `/cms-preview` and `/cms-preview/saved-block` routes.

### What the research says (R11 in research.md)

- Wagtail 6.4 shows a preview and a description of each block in the block picker, and lets editors drag blocks to
  reorder them. Wagtail 7.3 adds autosave, a settings group inside a block that starts hidden, and custom content checks
  that give live feedback in the Checks panel. The Checks panel already runs accessibility checks (empty headings,
  heading order, link text, alt text patterns) and shows word count, reading time and a readability score.
- The WordPress block editor rules: controls show only on the selected block; frequent actions stay in reach; advanced
  settings go out of the way, but nothing a block needs to work hides there; the block library is grouped and searchable.
- Editors value seeing the page beside the form, and being able to move from the preview back to the right place in the
  editor (TYPO3's side-by-side preview work; WordPress's Webflow benchmark).
- Wagtail's reference index counts where snippets are used, which makes "used on N pages" possible for saved blocks.

### What Sutra does

1. **Keep Wagtail's own frame and dress it.** Content, Promote and Settings tabs; the side-panel buttons (Status,
   Preview, Checks, Comments) at the top right; the save bar at the bottom with the autosave time, Save draft and
   Publish. This corrects the first pass, which put Publish in the top bar: moving it would mean copying Wagtail
   templates, which the plan rules out.
2. **Block cards you can read at a glance.** Each closed block is one 56 px card: drag handle, layout picture, name,
   one-line summary, a Visitors or Learners chip when the block is not for everyone, and its Look (for example
   "XL · Saffron"). An "add here" line shows between cards. The open block shows its words first; Look is folded into one
   line that repeats its choices.
3. **Look settings: six choices, the same in every block, each with a one-line hint.** Size (S, M, L, XL, Full), Tone
   (Plain, Soft, Saffron, Ink), Space (0, S, M, L), Emphasis (Normal, Raised), Show to (Everyone, Visitors, Learners)
   and Show on (All, Computers, Phones), plus a link name for in-page links. Show to is the audience option from
   module 2.
4. **Checks that know Sutra.** Besides Wagtail's own accessibility checks, the Checks panel warns when two saffron or two
   ink tiles share one screen height, and when the Hindi version is older than the English one, and names the blocks
   and what to change. The panel button shows the count.
5. **Block picker with a preview.** Search across purpose words ("donate", "verse"); the matches first, then blocks
   already on the page, then the groups (Layout, Text and media, Learning, Institute and support). The selected block
   shows a large drawing in the Sutra look, a description, which sizes suit it and where it is good for, and one Add
   button. On a phone the list fills the screen.
6. **Saved blocks show where they are used.** The list shows a drawing, the purpose, "Used on N pages" (a link to the
   pages), languages and state. The edit screen opens with "Publishing changes 4 pages" and names them, and its main
   button reads Submit for review when the review workflow is on. Its preview shows the block alone.
7. **New pages start from a layout.** The five starting layouts become picture cards that list their blocks and count
   them, beside the title and language.
8. **Preview is the real site with a slim bar.** Phone, tablet or computer; English or Hindi; Visitor or Learner (so
   the two homes can be checked); Outline blocks, which labels every tile with its block name and Look; Back to editor.
   The saved-block preview shows the block as a phone and a computer show it, side by side.

### Changes from the first pass

- Publish moves back to Wagtail's save bar; the side-panel buttons appear at the top right with the Checks count.
- Block cards gain the audience chip and the "add here" line; Look gets its own screen with hints and Show to.
- The block picker becomes a list with a preview pane instead of a grid of cards.
- New screens: new page from a layout, saved blocks list and editing, saved-block preview.
- The preview bar gains Visitor or Learner and Outline blocks.
- The admin side menu's link colour is fixed in the mockups (it was unreadable on navy).

### For the build

- Block cards: CSS on Wagtail's block header plus `label_format` summaries; the layout picture comes from the block's
  preview image (`just block-shots`), and the audience and Look chips from the settings group's summary.
- Look: the `LookBlock` from the plan, grouped with Wagtail 7.3's `form_layout` settings group so it starts hidden. It
  gains `audience` (all, visitors, learners) next to `visible_on`. The website hides a block whose audience does not
  match, after sign-in is known, so the page stays cacheable.
- Checks: custom content checks (Wagtail 7.3) for the tone rule and the Hindi date; both read the page body and the
  translation's last-edited time.
- Picker: Wagtail 6.4 block previews with a `description` on every block. Because the site is headless, the preview
  template shows the block's Sutra drawing from `block-previews/`; `preview_value` fills the text. Purpose words go in
  each block's search keywords.
- Saved blocks: the usage count and list come from Wagtail's reference index (the build checks that saved-block chooser
  placements are counted). The "Publishing changes N pages" note is a panel on the edit form.
- New page: the existing starter choice on the create form, drawn as cards with a small template change or a
  `RadioSelect` widget with pictures.
- Preview: `/cms-preview` reads `device`, `lang`, `audience` and `outline` from the URL; Outline blocks adds a label to
  each block wrapper in preview mode only. The saved-block preview renders the block twice, at phone and computer widths.
