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
| 6 | Read: Scriptures and Blog | 026e Gita pages (planned), `blog/` with article, category, tag and author lists | ✅ drawn |
| 7 | Sign-in and your account | `auth/*` (login, signup, verify, reset, error), `me/` (learning, questions, privacy, security, Telegram, welcome) | ✅ drawn |
| 8 | Shreeji Tutorials, public | `institute/[slug]`, register, apply, join, invite, for-institutes, `institute/my/[id]` | ✅ drawn |
| 9 | Shreeji Tutorials work area | `institute/work/[slug]/*`: today, students, registrations, batches, documents, records, courses, people, page, form, details | ✅ drawn |
| 10 | Admin lists and dashboard | Wagtail dashboard, page list, snippets: course setup, videos, YouTube sync, comments, suggested questions, Telegram, donations, reports, settings | ✅ drawn |
| 11 | Donate and certificate check | `donate/`, `donate/tell-us`, `check/`, `check/[code]` | ✅ drawn |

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

## 6. Read: Scriptures and Blog

Screens (group **Public site**): **Scriptures**, **Gita: the book and its chapters**, **Gita: a chapter**, **Gita: one
verse**, **Blog** and **Blog article**. They replace the first pass's single verse screen and its one-row blog.

Pages today: the Scriptures section is planned in slice 026e and not built (`/scriptures`, `/scriptures/bhagavad-gita`,
a page per chapter and per verse, with a section bar The Gita · Chapters · About this text). The blog is live (slice
018): `blog/` (`BlogListView`: intro, a featured article, category and tag chips, 12 cards a page with 16:9 covers,
numbered pages), the category, tag and author lists (the same view, filtered), and `blog/[article]` (`ArticleView`:
reading progress, header with text size, cover, a folded table of contents on phones and a side one on large screens,
body, tags, author boxes, like, share, comments, related articles), plus RSS feeds per language.

### What the research says (R13 in research.md)

- NN/g on tables of contents: put one near the top of long pages; in a side rail it can stay in view, in the main body
  it should not; on phones it moves into the body or folds; highlight the section the reader is in.
- Body text reads best at about 50 to 75 characters a line (Baymard); longer lines lose the reader at each line start.
- Scripture readers that work well give the reader control of what shows: Sefaria offers source only, translation only,
  or both (side by side or stacked); Quran.com lets readers turn transliteration on or off, change the size of the
  original and the translation separately, and pick a view (original, translation, word by word).

### What Sutra does

1. **Scriptures: one door per book.** The Gita takes the wide ink tile with its size, Continue where you left off and
   Start at chapter 1; the verse of the day sits beside it in saffron. Other texts get a quiet "more will come" tile,
   with no names promised.
2. **The Gita page shows all 18 chapters in one screen.** Compact cells (three across on computers, one on phones) with
   the number, Sanskrit name, plain name and verse count. Signed-in readers see a thin bar of how much of each chapter
   they have read; the chapter they are in is outlined, and Continue leads in saffron.
3. **A chapter is a list of verses.** Each row: verse number, first line in Sanskrit, one-line meaning; the last-read
   verse is marked. Beside it: Go to verse, a short summary, Roman letters on or off (remembered for the section) and the
   next and previous chapter. On phones Go to verse comes first.
4. **A verse page leads with the verse.** The Sanskrit is large in a saffron tile with Roman letters under it, and four
   small tools: Roman letters, smaller and larger text, copy. The meaning in the reading language comes first and larger;
   the other language follows in the same tile, smaller, so both are always there. Beside it: where you are in the
   chapter, Read the chapter, and what the shared card will show. Previous and next follow the meanings.
5. **The blog front page fills its rows.** The featured article takes eight columns with a 5:2 picture; three latest
   sit beside it as small rows. Earlier articles are rows (picture, category, title, a summary line on computers,
   author, date, reading time) with numbered pages. Categories with counts are the section bar; tags and the feed link
   sit in the side column. Category, tag and author lists use the same rows.
6. **Articles read comfortably.** A thin saffron line under the header shows progress. The text keeps about 68
   characters a line. On computers, On this page stays in view on the right and marks the current section, with like and
   share under it; on phones it is a folded box under the title, and like and share sit beside the tags. After the text:
   tags, the author, comments and three related articles as rows.

### Changes from the first pass

- The single verse screen becomes four: Scriptures, the Gita, a chapter and a verse.
- Meanings: the reading language leads and the other follows smaller, instead of two equal tiles.
- The blog gains an article screen; the front page gains rows for earlier articles, and categories move to the section
  bar.

### For the build

- Scriptures (026e): build in Sutra from the start. Chapter cells and verse rows are new small components; reading
  progress per chapter comes from the same "last read" store as Continue (per verse, signed-in only).
- Roman letters on or off and the text size are reader settings kept on the device, like the site's text size.
- The verse page keeps a place for recitation audio (026e), drawn later when recordings exist.
- Blog: `ArticleCard` gains a row variant for lists; the featured card keeps a cover at 5:2. Category counts come from
  the blog endpoint (to add if missing).
- Article: limit the body to `max-width: 68ch`; keep the existing `ReadingProgress`, table of contents and
  `TocHighlighter`, moving the desktop one into a sticky side tile and like and share under it.

## 7. Sign-in and your account

Screens (group **Your account**): **Sign in**, **Create account**, **Codes and checks**, **My account: profile**,
**My account: sign-in & security**, **My account: privacy**, **My account: Telegram**, **My learning** and **My
questions**. They replace the first pass's Sign in and My Learning screens.

Pages today: `auth/login` (email and password, a two-step code step, "Continue with" buttons for the sign-in methods the
server turns on), `auth/signup` (full name, email, password of at least 10 characters, a terms tick box),
`auth/verify` (6-digit email code with a resend countdown and "Wrong email? Start again"), `auth/reset` (email, then
code and new password), `auth/error` and `auth/callback`. Under `me/`, `AccountShell` gives five sections: Profile,
Sign-in & security, Privacy, My learning, My questions; Telegram and the phone welcome are reached from cards.

### What the research says (R14 in research.md)

- Sign-in forms (web.dev): labels above fields, the right autocomplete values so password managers fill them, a Show
  password button, the fields and the button near the top so a phone keyboard does not cover them, and buttons that
  say what they do ("Sign in", "Create account").
- Code entry (GOV.UK Design System): one field with the number keyboard and one-time-code autofill, a plain heading
  that says where the code went, and a link for when it has not arrived.
- Account pages (Baymard): uniform cards with clear headings and little text; show the way to a feature, not its
  details; keep pictures and promotions out of the way.

### What Sutra does

1. **One short form with its reason beside it.** Sign in and Create account are a form tile and a quiet tile (what a
   free account adds, or what happens next). Forgot password? sits on the password line; Google sits under an "or"
   line, one button per sign-in method the server turns on. The password rule shows under the field before anyone
   types.
2. **Every code step looks the same.** One wide field with large spaced digits, a single button, and the way out under
   it: a resend countdown, Start again, or a recovery code. The phone welcome after the first sign-in has Save and
   Later as equal buttons.
3. **One account page with a section bar.** Profile, Sign-in & security, Privacy, My learning and My questions share
   one title bar; on phones the bar scrolls sideways. Each section is a main tile of eight columns with small cards in
   the side column.
4. **Profile in one tile.** Photo with its rule, then fields in two columns: name, email (shown, locked), phone with a
   Verified chip, preferred language. Side cards: More about you, Telegram, Shreeji Tutorials.
5. **Two-step setup in three numbered steps.** Scan the code or type the key, then enter the code; an Off or On chip
   shows the state. On phones the QR code is hidden and a button opens the authenticator app. Password and the ways to
   sign in are two short side tiles.
6. **Privacy: three plain tiles.** What you agreed to (dated list), Download my data (steps shown in place, with a
   green Ready box), and Delete my account alone at the bottom with a red edge and the 30-day rule.
7. **Telegram as three steps.** One tick to agree to updates, Open Telegram, the steps that follow and a waiting line;
   the QR code tile shows on computers only.
8. **My learning: Continue, then tabs.** The next lesson in the ink tile, the path in progress beside it, then In
   progress, Completed, Saved and Paths as tabs with counts over one list.
9. **My questions: status chips.** Each question shows Sent, Planned, Answered, Not answered or Withdrawn as a coloured
   chip, with the video link, the reason or our note on the same row, and Withdraw while it is still Sent. Filter chips
   with counts; a side tile explains the steps and holds "Show my name if answered".

### Changes from the first pass

- Sign in and My Learning become nine screens; account pages share one section bar.
- My Learning loses the weekly streak tile, which the site does not track; the path in progress takes its place.
- The section bar (`.tabs`) now scrolls sideways on phones on every screen, as the notes already said, instead of
  wrapping onto two lines.

### For the build

- `AuthCard` keeps its job; the second tile is a new small part shown beside it on computers and below it on phones.
- A shared code field (number keyboard, `autocomplete="one-time-code"`) serves verify, two-step and reset.
- `AccountShell` gains the Sutra title bar with the section bar; the active section scrolls into view on phones.
- Status chips for questions map to the existing statuses (new, accepted, answered, declined, withdrawn) and reasons.


## 8. Shreeji Tutorials, public

Screens (group **Shreeji Tutorials**): **Shreeji Tutorials page**, **Another institute's page**, **Register**,
**Joining slip and invitation**, **My Shreeji Tutorials**, **For institutes** and **Open an institute**. The first
replaces the first pass's institute screen.

Pages today: `institute/[slug]` (the centre's CMS page, or `InstituteFace` for other institutes: logo, name, city,
Register, Call and WhatsApp, then Teachers, Pictures and Contact), `institute/register` (the registration form for
Shreeji's own centre), `institute/apply` and `apply/[slug]` (open an institute, inside `AccountShell`), `join` and
`join/[code]` (the joining slip), `invite/[token]` (staff invitation), `for-institutes`, `institute/my/[id]` (one
registration), and the family side of `/institute/work` (`MyStudents`, places, apply, slip).

### What the research says (R15 in research.md)

- Local business pages (BrightLocal, 2014, a hint only): people look first for what is offered, prices, the phone
  number, the place and the hours.
- Forms (GOV.UK Design System): one question per page to start, say why each question is asked, one-sentence hints,
  and after a one-time action a clear message instead of the form again.

### What Sutra does

1. **The centre's page answers "can I join?" in the first screen.** The saffron story tile (what is taught, new
   batches, three numbers) sits beside the Students and families door: Register, I have a joining slip and My Shreeji
   Tutorials as three rows with one-line hints. WhatsApp and Call stay in the title bar.
2. **Programs as one tile of cells.** Five programs become compact cells with a subject colour and icon (three columns
   on a computer, one on a phone) instead of five tiles. Teachers are two short tiles; pictures are a sideways strip
   with See all; Visit us is one ink tile with WhatsApp, Call and Directions.
3. **Every institute gets the same compact page.** Logo, name and town with Register, Call and WhatsApp; about and
   subject chips in the wide tile, Contact (address, phone, office hours) beside it; teachers as cells; pictures as a
   strip; a Register tile at the end that opens the form in place.
4. **Register is one form with what happens next beside it.** "Who is the student?" first as two buttons, the
   student's details in two columns, the course as selectable cards, and Send the registration. The side tile says
   who reads it, the three next steps and that it can be corrected or taken back; after sending it becomes the green
   thank-you with See it in my account and Register another student.
5. **Slip and invitation in short tiles.** The slip is two steps: the code, then who you are (parent or the student)
   with Connect and Another code. The invitation names the institute, town and roles with one Accept button; both
   say which account connects. Used or expired invitations say so and point to the head of the institute.
6. **My Shreeji Tutorials: one tile per student.** Institute and number, course and batch, this month's attendance as
   a bar with absent days, and papers from the institute. Registrations I sent sit beside it with status chips (New,
   In contact, Waiting list, Accepted, Not accepted) and Correct or Take back while they wait. Your institutes and Use
   the slip are two small tiles at the end.
7. **For institutes in one screen.** An ink tile with the offer and Open an institute, a saffron tile for "Your records
   stay yours", three equal tiles for Reach, Organisation, and Documents and attendance, and How you join as three
   numbered cells. The "other institutes can join later" line stays.
8. **Open an institute: one check, then one form.** Telegram first (a green line once connected), the kind as three
   buttons, details in two columns, the paper as a drop box that says who sees it and when it is deleted. The side
   tile shows what happens after sending and the status chip; later the page shows the status instead of the form.

### Changes from the first pass

- The institute screen becomes seven screens. Programs move from five separate tiles into one tile of cells, and the
  door gains hints for each way in.
- Program sample details on the centre's page say only the subject; the real class ranges come from the CMS.

### For the build

- New small parts: a logo square, a picture strip (`hscroll` of 4:3 pictures), a radio row, and a dashed upload box.
- `InstituteFace` and the centre's CMS page share the same tile layout so every institute's page looks alike.
- Registration and application sent states reuse the green box from the account pages (`.okp`).

## 9. Shreeji Tutorials work area

Screens (group **Shreeji Tutorials**): **Home**, **Today**, **Attendance of a batch**, **Registrations**, **One
registration**, **Students**, **One student**, **Documents**, **New receipt**, **Courses and batches**, **People** and
**Public page**, each titled "My Shreeji Tutorials: …". They replace the first pass's work screens.

Pages today: `institute/work/[slug]/*` inside `InstituteShell` (Home, Today, Registrations, Students, Documents,
Courses, Public page, People, Details, History; teachers see My batches in place of Courses), with "You are: {roles}"
at the top. Details, the registration form settings and History use the same form and list patterns and are not
drawn.

### What the research says (R16 in research.md)

- Tables on phones (NN/g): plan for the computer, cut weak columns, keep the rest readable, show there is more.
- Key facts (GOV.UK summary list): label and value rows with Change beside them; real tables stay tables.
- Steps (GOV.UK task list): numbered steps with their state show what is left.

### What Sutra does

1. **One frame for all work pages.** The side rail starts with the institute card (name, town, "You are: Head, Front
   desk"), then the pages in today's order, with a small saffron count on Registrations. On a phone the rail becomes
   tabs under the title, and each page's main button sits in the title bar.
2. **Home is today's work.** Six buttons by role (Today, Registrations with its count, Students, Documents, Courses,
   Public page) in one tile, a line on what teachers and page managers see, and First steps beside it as five
   numbered rows that the head can hide.
3. **Attendance in one screen.** Today lists the batches, not yet marked first, with Marked or Not marked. A batch's
   attendance is a grid of student cells, all present to start; a tap marks absent. A sticky bar says "2 absent of
   18", who saved last and when, and holds Save attendance. Day arrows move between days, and the month sheet tile
   gives PDF and Excel.
4. **Registrations as a short table.** Filter chips with counts (To decide first), then Name, Course, Sent and
   Status, with "Nobody has looked at it" as a chip. The share tile beside it holds the link, WhatsApp, Copy and the
   printed form. One registration shows the answers as a list, the parent's agreement, a warning when the student may
   already be there, and an ink "Your decision" tile with the batch and the four answers.
5. **Students and one student.** The list is a toolbar, a total, a table and a pager, with Download for Excel and Add
   a student. One student opens with photo, facts and actions, To print beside it, then tiles for documents, photo
   and papers, who sees this student, and who looked and who changed.
6. **Documents and a new receipt.** Search, kind and month above a table of name, kind, number and date, with
   Cancelled as a chip and a Kinds of paper tile. A new receipt is one form (student, amount, paid by, reference,
   date, language); the result tile shows the number, the check code, who made it, Download PDF, Send, and Cancel this
   paper.
7. **Courses with their batches.** Each course is a tile with its batches as rows: Full or Closed chips, a seat bar,
   Attendance and Students, and New batch at the end.
8. **People and the public page.** People is a list with role chips, Change roles and Remove, open invitations with
   Take back, and Leave this institute; Invite sits beside it with roles as checkboxes and a ready link. The public
   page is a form (about, hours, WhatsApp, logo, a picture strip with captions, teachers, the agreement box left empty)
   with the page's state and See the public page beside it.

### Not in the app today (proposals)

- The count of new registrations in the rail and on the Home button.
- The share tile always beside Registrations (today the link is a switch).
- Day arrows on a batch's attendance, and batches not yet marked listed first on Today.
- The Kinds of paper tile on Documents.
- Paid by as a segmented choice on the receipt form.

### For the build

- New small parts: the rail count, the attendance cell grid with its sticky save bar, batch rows with a seat bar, and
  a scrolling chip filter.
- Tables use `.tbl`, which turns into labelled cards on phones.
- Every count, name and number in the mockups is sample data in the app's real formats (student 2026-0142, receipt
  2026-27/0119, a 10-character check code).

## 10. Admin lists and dashboard

Screens (group **Admin**): **dashboard**, **page list**, **comments to review**, **suggested questions**, **videos**,
**YouTube sync**, **Telegram posts**, **donations**, **course analytics** and **site settings**. The first two replace
the first pass's admin screens.

Pages today: the Wagtail admin ("Workspace") with the menu grouped by job in `workspace/menu.py` (Dashboard, Pages,
Content, Courses, Blog, Community, Telegram, Shreeji Tutorials, Donations, Reports, Settings, Help), dashboard panels
in `workspace/panels.py` (quick actions, Getting started, Needs your attention, How the site is doing, plus Wagtail's
review, recent edits and locked pages panels), and snippet lists for videos, comments, suggested questions, Telegram,
donations and more. The rail in the mockups now follows that order and includes Blog.

### What the research says (R17 in research.md)

- Tables (Carbon): pick rows with boxes, one bar of bulk actions over the table, a … menu per row, search and filters
  in one toolbar, 40 px rows.
- Dashboards (NN/g): one view read at a glance; amounts as bars or plain figures, colour only as a repeat.

### What Sutra does

1. **The dashboard is one screen.** The seven New buttons sit in one slim row. Needs your attention lists only items
   with something waiting, each with a count square. Getting started shows "5 of 7 done" as a bar and lists only the
   steps left, with Show the done steps. How the site is doing keeps its three numbers and the 7/30/90 days switch;
   the most active courses sit beside it. Wagtail's review and recent edits panels follow as two short lists.
2. **One list pattern for every snippet.** Filter chips with counts in place of the Show select, a search bar, a
   40 px table that turns into short wrapped rows on a phone, and the page's main buttons in the title bar.
3. **Bulk actions in one bar.** On Comments to review (Approve, Hide) and Donations (Mark verified, Approve for wall,
   Remove from wall), ticking rows shows a saffron bar over the table with the count, the actions and Cancel.
4. **The page tree as a table.** A path line, child counts on each page that has pages under it, languages and status
   as chips, and one … menu per row.
5. **Work beside the list.** Suggested questions opens the decision beside the list; YouTube sync opens the picked
   playlist's videos and recent syncs under the list; course analytics opens the picked course's funnel as bars.
6. **Videos and Telegram posts keep their columns.** Videos show processing progress in the row. Telegram posts keep
   the next-step button (Send or schedule, Change or stop, Try again, Open) in each row.
7. **Settings in four tiles.** Contact, Social, Donations (UPI) and Likes and comments, two across on a computer, with
   their hints and one Save bar.

### Not in the app today (proposals)

- Counts on the rail groups (Community, Telegram, Shreeji Tutorials); today the count is inside the submenu label.
- Filter chips with counts in place of the Show select.
- Getting started listing only the steps left, with a done bar.
- The decision beside the suggested-questions list, the playlist under the YouTube sync list, and the course funnel
  beside the analytics table (each is its own page today).
- Child counts and a … menu per row in the page list.

### For the build

- These are Wagtail templates and CSS on the existing views; no view logic changes except the counts on the rail
  groups, which reuse `attention.count`.
- New small parts: the count square, the bulk bar, a compact phone table (`.tbl.cmp`), and a selected-row tint.
- Help stays at the end of the rail as in Wagtail; it is not drawn.

## 11. Donate and certificate check

Screens (group **Public site**): **donate** [`#donate`], **donate: tell us** [`#donate-tellus`], **is this paper real?**
[`#check`] and **paper check: the answer** [`#check-result`]. The first replaces the first pass's donate screen, which
drew a goal and supporters in made-up shapes.

Pages today: `donate/` renders the Donate page from the CMS (its body is ordinary blocks: the UPI donation card #24,
goal progress #25 and the supporters wall #35); `donate/tell-us` is the optional "I donated" form; `check/` and
`check/[code]` use `CheckPaper`, which answers with the issuer, kind, number and date and never a name.

### What the research says (R18 in research.md)

- Confirmation and result pages (GOV.UK): the outcome in a coloured panel with no controls inside it, the details and
  next steps under it.
- UPI (slice 009): the pay link, per-app buttons on an iPhone, the QR, Copy and the wall rules stay as built.

### What Sutra does

1. **Donate in one screen on a computer.** The UPI card takes eight columns and its QR the other four, open, instead of
   one tall card. The goals follow two across with the amounts written out and the percent at the end of the bar; a
   reached goal turns green and says Goal reached. The supporters wall is rows of name, message and month, three across,
   in place of one card per supporter.
2. **On a phone the pay button comes first.** Suggested amounts, then Pay with UPI app (per-app buttons on an iPhone),
   then the UPI ID with Copy, the hint for a phone without a UPI app, Show QR code, and I donated, tell us.
3. **Tell us with its promises beside it.** The form keeps its three optional fields and the wall tick with its note; a
   side tile says no email or phone is asked, the amount never shows and the wall waits for review. After Send the
   thank-you panel replaces the form.
4. **The paper check shows where the code is.** One wide field in spaced capitals with its example, one Check button,
   and a small drawing of a paper with the QR and the check code marked.
5. **The answer as a band.** Real and valid in green with a tick; the four facts two across under it; the compare line;
   then a field to check another code.

### Not in the app today (proposals)

- The QR open beside the card on a computer (today it opens on wide screens only where the browser supports styling
  `details`; Sutra draws it always open there).
- The supporters wall as rows three across instead of cards.
- The side tile on Tell us and the drawing of where the code is on `/check`.
- Cancelled and expired answers in amber rather than red, since the paper is real; "no paper has this code" stays a
  warning.
- A "check another code" field under the answer (today the field sits under the answer as the full form).

### For the build

- Layout only: `UpiDonation`, `GoalProgress`, `SupportersWall`, `TellUsForm` and `CheckPaper` keep their data and
  rules; the changes are class names, the grid spans and the new band style for the answer.
- New small parts: the UPI ID row (`.w11id`), the wall rows (`.w11wall`) and the answer band (`.w11ok` with an amber
  variant).

## 12. Polish round: covers, states, motion and the shared sign-in

**Asked**: 2026-12-20, by the owner: "i want you to improve our new ui more". A fresh look at all 75 screens found four
weak spots, and this round fixes them. Research: R19.

1. **Covers looked like empty colour blocks.** Every course already has a 16:9 cover picture, but the mockups drew a
   flat pastel box with the title typed into it, and then the title again underneath. Now covers are drawn as
   pictures (stand-ins with a subject motif, since the real ones are uploaded by staff), the title appears once under
   them, and the picture carries only small labels: the length bottom right, हिंदी top left for Hindi courses, and a
   thin progress line along the bottom edge once started. The course page shows the cover with the trailer's play
   button; the home page leans a few covers into the right of the first tile on a computer; learning paths, Answers,
   the blog and My learning use small covers in their rows. Screens: `#home`, `#home-learner`, `#catalog`, `#course`,
   `#answers`, `#blog`, `#blog-article`, `#mylearning`.
2. **No waits or failures were drawn.** New screen `#states`: a page skeleton after 1 second, a spinner for one part,
   an empty list with one next step, a failure with Try again, an offline line, a field error and the note after a
   change, with Undo where it can be undone.
3. **No rules for depth and movement.** New screen `#motion`: four heights (flat, lifts on hover, floating, over the
   page), the times for each move, and what changes when reduce motion is on. Course cards and the featured article
   now lift slightly on hover, and buttons press in.
4. **Sign-in screens predated 026g.** `#signin` now puts Google first and then one email field that sends a code, with
   "Use my password" for people who have one; `#signup` folds the password away as optional; `#auth-codes` uses the live
   wording and adds where else the email might be; new `#signin-site` draws the plain "Sign in to Community" page and
   the sign-out question.

### Decided by the owner

- **Code first on Sign in** (owner, 2026-12-20: "Code first"). The live page asks for email and password, with "Email
  me a code instead" under it; Sutra's Sign in leads with Google, then one email field that sends a code, then "Use my
  password". Both work with 026g; only the order on the page changes.

### For the build

- Covers: `next/image` with the course's own cover and `cover_alt`; the stand-in art in the mockup is only for drawing.
  Paths without a cover fall back to the subject colour with its motif.
- States: reuse `Skeleton` and `EmptyState`; add a `Toast` and an offline line; the skeleton waits 1 second before
  showing.
- Motion: put the times and curves in CSS variables (`--dur-press: 100ms`, `--dur-hover: 150ms`, `--dur-open: 250ms`,
  `--dur-close: 200ms`) and honour `prefers-reduced-motion`.
- Sign-in: copy is already in `messages/*.json` (`auth.login.*`, `auth.signup.*`, `auth.site.*`); only the order on
  the Sign in page would change.
