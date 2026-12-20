# Research: Sutra design (Slice 026f)

Date: 2026-12-16. Sources were read on that day; quotes are paraphrased unless marked.

## R1. Where the space goes today (measured)

Live site, remote browser, 1366 px and 500 px wide, and the code on `main` (83be30b).

| Area | Today | Source |
| --- | --- | --- |
| Home height at 1366 px | about 3,180 px for hero, numbers, one article, Shreeji band, donate strip, 3 questions | full-page screenshot |
| Hero | about 500 px; headline up to 60 px (`--text-5xl`) | screenshot, `tokens.css` |
| Numbers band | about 200 px for 4 numbers | screenshot |
| Space between blocks | BlockFrame `md` = `py-10 md:py-14` (40/56 px each side, default); `lg` 56/80; `xl` 80/112 | `blocks/BlockFrame.tsx`, `cms/blocks/common.py` |
| Content width | `max-w-6xl` (1152 px) default, `max-w-3xl` narrow | `BlockFrame.tsx` |
| Header and tab bar | 64 px each; tab labels 11 px | `SiteHeader`, 026b spec |
| Coming soon pages | `py-20 md:py-28` | `ComingSoon` |
| Visual language | "generous whitespace", 16 px card radius, soft shadows, 8 px grid | `docs/05-information-architecture.md` |

Finding: the space problem is spacing and layout (one full-width band per block, tall heroes), not text size. Text should
not shrink (026b already asks for bigger text).

## R2. Spacing systems

- **IBM Carbon spacing** (https://carbondesignsystem.com/elements/spacing/overview/): a fixed scale 2, 4, 8, 12, 16, 24,
  32, 40, 48, 64, 80, 96, 160 px; space is used to group and to let the eye rest; move one or two steps down the scale at
  small breakpoints rather than scaling everything.
  Taken: the 4 px-based scale and the "step down on phones" rule.
- **Atlassian spacing** (https://atlassian.design/foundations/spacing): tokens named by size, a small set used for
  "inside a component" and a larger set for "between components".
  Taken: two token groups, `--pad` (inside a tile) and `--gap` (between tiles).
- **Material density** (https://m3.material.io/blog/material-density-web; the page needs JavaScript, only its summary was
  read): default, comfortable and compact densities that change component height, not text.
  Taken: three named density levels that change row height, padding and gap, never body text.

## R3. Bento layouts

Bento grids (modular tiles of different sizes on one grid, from Apple product pages and dashboard UIs) are among the most
cited web trends of 2025 and 2026:
https://mockuuups.studio/blog/post/best-bento-grid-design-examples/,
https://www.designrush.com/trends/web-design-trends,
https://studiomeyer.io/en/blog/bento-grid-layouts.md,
https://www.netguru.com/blog/top-web-design-trends.
Common advice across them: one tile shape with consistent corners and gaps; vary tile size, not style; let the most
important tile be the largest; collapse to one or two columns on phones.
Taken: tiles with spans S/M/L/XL/Full on a 12-column grid, 2 columns on phones (two S tiles may pair).

Risk noted: bento pages can look busy. Rules in `plan.md`: one ink tile and at most one saffron tile per screen height;
subject tints only on course covers and icons.

## R4. Wagtail admin: what can change safely

- **Wagtail 7.1** (https://docs.wagtail.org/en/stable/releases/7.1.html): collapsible StructBlock (a settings struct can be
  `collapsed=True`), block types always shown on collapsed StreamField blocks, better `label_format` summaries, `form_attrs`
  on all blocks, callable `preview_value`, the preview panel can load a cross-domain headless frontend, live preview keeps
  its scroll position, image listings in grid or list.
- **Wagtail 7.3** (https://docs.wagtail.org/en/latest/releases/7.3.html): settings and custom block layouts for StructBlock
  (a settings group hidden by default), autosave, custom content checks.
- **Accessibility features** (https://guide.wagtail.org/en-7.1.x/concepts/accessibility-features): keyboard shortcuts,
  pinned rich-text toolbar, sidebar, minimap and side panel remembered in the browser. There is no built-in admin density
  setting, so density comes from our `workspace.css` on Wagtail's CSS variables.

Taken: Look settings as one collapsed settings group in every block; summaries through `label_format`; preview panel
default open; density by CSS only (no copied core templates).

## R5. Devanagari

W3C Devanagari layout requirements (https://www.w3.org/TR/deva-lreq/) explain why Devanagari needs room above and below
(matras, conjuncts) but give no numbers. The site already uses line-height 1.75 for Hindi body and 1.4 for headings
(`globals.css`). Sutra keeps body 1.7 and headings 1.45 for Hindi, and Hindi body one step larger (18 px) than English
(17 px), because matras at small sizes are hard to read (026b).

## R6. Premium feel without weight

Premium in the references comes from restraint: fewer colours per screen, consistent corners, hairline borders instead of
shadows, real hierarchy in type, and generous inner padding in a few hero tiles only. A serif display face is a common
signal (editorial sites, learning brands). Fraunces (variable, Google Fonts) and Noto Serif Devanagari pair in weight and
x-height; both load with `display: optional` so they never cause layout shift. Cost: about 40 KB of font files on first
visit, outside the JS budget. Decision for the owner (spec, question 1).

## R7. Alternatives considered

| Option | Why not |
| --- | --- |
| Only shrink paddings in BlockFrame | Fixes height but keeps one-block-per-row pages and lonely cards; no help for the admin |
| A new UI library (Mantine, Chakra) | Already rejected for the budget (ADR-0015, 2026-12-02) |
| A free-form page builder (drag anywhere) | Owner chose design freedom inside the system (018a); harder to keep Hindi, phone and contrast right |
| Separate look for the admin | The owner asked for one style "universally adapted by every feature and page"; the preview must match the site |

## R8. Site frame: header, menus, search, footer (module 1)

Read on 2026-12-16 for [modules.md §1](modules.md#1-site-frame).

- **Mega menus** (NN/g, https://www.nngroup.com/articles/mega-menus-work-well/): a large two-dimensional panel with all
  options visible; group by the user's model; each option once; short labels with the key word first; open on click, or
  on hover after about 0.5 s and keep it open on a diagonal move; keep search out of the menu; strong border or shadow;
  top-level items should also lead to a plain page listing the options.
  Taken: two-column panel with hints, disclosure buttons, hover delay, "Everything in Learn" link, search in the header.
- **Mobile navigation** (NN/g, https://www.nngroup.com/articles/mobile-navigation-patterns/): tab bars suit four or five
  places with labelled icons; a menu holds more but is less seen; labelling it "Menu" helps; judge the header's total
  clutter.
  Taken: five labelled tabs, the last one "Menu"; header on phones keeps only logo, search and you.
- **Search suggestions** (NN/g, https://www.nngroup.com/articles/site-search-suggestions/): style typed and suggested text
  differently; every suggestion must have good results; show scope as its own element; keep phone suggestions plain.
  Taken: bold typed words, kind chips as the scope, plain rows on phones.
- **Footers** (NN/g, https://nngroup.com/articles/footers): utility links on every site; doormat navigation for long
  pages; group and order the links; don't hide the footer in an accordion on phones.
  Taken: four short columns plus the address, two columns on phones, nothing folded.
- **Focus under sticky headers** (W3C, https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html and
  technique C43, https://www.w3.org/WAI/WCAG22/Techniques/css/C43): a sticky header must not hide the focused item;
  `scroll-padding` keeps it in view.
  Taken: `scroll-padding-top: 72px`.

## R9. Home page (module 2)

Read on 2026-12-16 for [modules.md §2](modules.md#2-home).

- **Home page principles** (NN/g, https://nngroup.com/articles/homepage-design-principles/): say who you are and what you
  do; show examples of real content above the fold; prompt clear next actions; keep it simple and avoid needless motion.
  Taken: the ink tile says it in one line, with subjects, the verse and courses in the first screen.
- **Carousels** (Baymard, https://baymard.com/blog/homepage-carousel): most users see only the first slide, auto-rotation
  hurts, and on phones it should never run by itself; static sections serve better.
  Taken: no carousels anywhere on home; fixed rows of three or four with "See all".
- **Online learning sites** (Baymard, https://baymard.com/industries/online-learning-ux): an overview of where learners
  struggle, used as background only.
  Taken: the signed-in home starts from the learner's next lesson.

## R10. Courses and learning (module 3)

Read on 2026-12-16 for [modules.md §3](modules.md#3-courses-and-learning).

- **Filters on phones** (NN/g, https://www.nngroup.com/articles/mobile-faceted-search/): a tray over the results, not a
  separate screen; keep the result count pinned; label the button "Filter" in words; update results as choices change.
  Taken: the right-hand tray with a counted Show button.
- **Applied filters** (Baymard, https://baymard.com/blog/how-to-design-applied-filters): show what is applied above the
  list on every device, with a quick remove for each; on phones a sideways-scrolling row.
  Taken: chips with a cross and Clear all above the cards.
- **Course websites** (University of Minnesota, https://open.lib.umn.edu/guidelinesforonlineteaching/chapter/user-experience-for-course-websites/):
  the same layout for every recurring page, clear headings, link text that makes sense alone, and clear next steps.
  Taken: one course page pattern, chapter rings, and one Done, next lesson button.
- **Playing accessible media** (W3C WAI, https://w3c.github.io/wai-media-intro/accessible-media/playing): a visible
  captions button, a transcript where there is one, and caption styles people can change.
  Taken: CC in the player bar and a Transcript tab.


## R11. Editing pages (module 4)

Read on 2026-12-16 for [modules.md §4](modules.md#4-editing-pages).

- **Wagtail 6.4** (https://docs.wagtail.org/en/latest/releases/6.4.html): previews for StreamField blocks, shown in the
  block picker with a description; drag-and-drop reordering in StreamField and InlinePanel.
  Taken: the picker's preview pane and descriptions; drag handles on block cards.
- **Wagtail 7.3** (https://docs.wagtail.org/en/latest/releases/7.3.html): autosave for pages and snippets; settings and
  custom layouts for StructBlock (`form_layout`, `BlockGroup`, a settings group hidden at first); custom content checks.
  Taken: the autosave time in the save bar, Look as a hidden settings group, Sutra checks.
- **Content checks** (https://guide.wagtail.org/en-7.3.x/reference/content-checks/): the Checks side panel shows word
  count, reading time and readability, and runs accessibility rules (labels, empty headings, heading order, alt text
  patterns, meta description). Taken: the Checks panel as the place for Sutra's own rules.
- **Reference index** (https://docs.wagtail.org/en/latest/advanced_topics/reference_index.html): Wagtail counts where
  images, documents and snippets are used, including inside StreamField; best effort. Taken: "Used on N pages" for saved
  blocks, with a build check.
- **WordPress block editor interface** (https://developer.wordpress.org/block-editor/explanations/user-interface/):
  controls only on the selected block, good defaults, frequent actions in the toolbar, advanced settings in the sidebar
  but nothing essential there, a grouped and searchable inserter. Taken: words first, Look folded, a searchable picker.
- **Benchmarking Webflow** (WordPress design, https://make.wordpress.org/design/2018/11/30/benchmarking-webflow/): a
  preview that is quick to enter and leave, with a size switcher. Taken: the preview bar's device switch and Back to
  editor.
- **TYPO3 side-by-side preview** (https://news.typo3.com/article/content-preview-the-journey-of-a-side-by-side-budget-idea):
  editors want the page beside the form and a way from the preview back to the right record. Taken: the preview panel
  beside the editor and Outline blocks; a click-to-edit link is left for later.

## R12. Answers (module 5)

Read on 2026-12-16 for [modules.md §5](modules.md#5-answers).

- **Stack Overflow, A/B testing the new question form**
  (https://stackoverflow.blog/2019/11/12/research-update-a-b-testing-the-new-question-form/): one form with guidance in
  place raised the share of people who went from Ask to a posted question by 3%; quality dipped at first and caught up.
  Taken: one form with tips beside it, not a wizard.
- **Stack Overflow, the Ask Wizard**
  (https://stackoverflow.blog/2022/10/27/introducing-the-ask-wizard-your-guide-to-crafting-high-quality-questions):
  step-by-step guidance starting with the title, to avoid duplicates; better completion and fewer deleted questions.
  Taken: the question box first, similar answers shown inline before sending.
- **NN/g, instructional video guidelines** (https://www.nngroup.com/articles/instructional-video-guidelines/): short
  videos with chapters and captions, video at the top, text that matches the video, length shown near the title or
  picture. Taken: chapters, the length on pictures and beside the title, the written answer as the text version.
- **GOV.UK accessibility blog, video transcripts**
  (https://accessibility.blog.gov.uk/2025/03/13/text-digitised-and-videotape-video-transcripts-help-everyone-not-just-people-with-access-needs/):
  transcripts help everyone check relevance, read without sound and copy text; put them below the video and check
  automatic ones. Taken: a Transcript fold, left for later until captions exist.
- **Baymard, filter UI** (https://baymard.com/blog/ecommerce-filter-ui): applied filters as removable chips with Clear
  all, counts beside options, chips or a sheet on phones. Taken: applied chips, Clear all, subject counts.
- **Google, video structured data** (https://developers.google.com/search/docs/appearance/structured-data/video):
  chapters marked up as Clip can appear as key moments in Search. Taken: Clip JSON-LD from the chapters.

## R13. Scriptures and Blog (module 6)

Read on 2026-12-16 for [modules.md §6](modules.md#6-read-scriptures-and-blog).

- **NN/g, table of contents** (https://nngroup.com/articles/table-of-contents): near the top; sticky only in a side
  rail; on phones in the body or folded; highlight the current section as the reader scrolls. Taken: sticky On this page
  on computers, folded box on phones, current section marked.
- **Baymard, line length** (https://baymard.com/blog/line-length-readability): 50 to 75 characters a line; longer lines
  make it hard to find the next line, shorter ones break the rhythm. Taken: article text at about 68 characters.
- **Sefaria, bilingual layout**
  (https://help.sefaria.org/hc/en-us/articles/18612240702620-How-to-Select-Your-Bilingual-Text-Layout): source only,
  translation only, or both, side by side or stacked, from one text menu. Taken: both meanings always shown, the
  reader's language first; Roman letters as a switch.
- **Quran.com, reading settings**
  (https://quran.com/explore/build-your-personalized-quran-experience): views for the original, translation, and word by
  word; transliteration on or off; separate sizes for the original and the translation; reciter choice. Taken: Roman
  letters switch and text size on the verse page; word by word and audio left for later steps of 026e.

## R14. Sign-in and your account (module 7)

Read on 2026-12-16 for [modules.md §7](modules.md#7-sign-in-and-your-account).

- **web.dev, sign-in form best practices** (https://web.dev/articles/sign-in-form-best-practices): labels above fields,
  `autocomplete` values (`username`, `current-password`, `new-password`), a Show password button, fields and button
  near the top on phones, separate sign-in and sign-up forms, buttons named for what they do. Taken: all of these on
  Sign in and Create account.
- **GOV.UK Design System, confirm a phone number**
  (https://design-system.service.gov.uk/patterns/confirm-a-phone-number): one code field with `inputmode="numeric"` and
  `autocomplete="one-time-code"`, a heading that says where the code went, a "not received" link, clear errors.
  Taken: one shared code field for verify, two-step and reset, with the way out under the button.
- **Baymard, account dashboard cards** (https://baymard.com/blog/cards-dashboard-layout): uniform cards, prominent
  headings, lean text that points to the feature, pictures and promotions kept out of the way. Taken: the account
  side cards (More about you, Telegram, Shreeji Tutorials) as short, alike cards.


## R15. Shreeji Tutorials, public (module 8)

- **BrightLocal, what local consumers want from local business websites** (2014 survey of 811 people in the US and
  Canada, https://www.brightlocal.com/research/what-local-consumers-want-most-from-local-business-websites/): the top
  wants are what the business offers, prices, phone number, location and opening hours ("Product, Price, Place, Phone
  number"). Old and not about India, so a hint only. Taken: the institute page shows programs, Call and WhatsApp, and
  the address with hours in the first two screens; fees stay a WhatsApp question, as today.
- **GOV.UK Design System, question pages** (https://design-system.service.gov.uk/patterns/question-pages): start with
  one question per page, say why each question is asked, keep hint text to one short sentence, and after a one-time
  action such as sending an application show a sensible message instead of letting people send it again. Taken: the
  slip asks one thing per step; Register and Open an institute stay one short form each (few fields, people fill them
  once), with "Who is the student?" and "What is it?" asked first and one-line hints; after sending, the form becomes a
  thank-you box, and the application page shows its status instead of the form.


## R16. Shreeji Tutorials work area (module 9)

Read on 2026-12-16 for [modules.md §9](modules.md#9-shreeji-tutorials-work-area).

- **Nielsen Norman Group, mobile tables** (https://www.nngroup.com/articles/mobile-tables/): design the table for the
  computer first, then cut the weakest columns for the phone; keep what is left readable instead of shrinking it; do
  not ask people to turn the phone; keep the header and the first column in view; show that more columns exist; let
  people pick columns or open a row for more. Taken: the Students, Registrations and Documents tables keep four or
  five columns on a computer and turn into labelled cards on a phone, with the name first and Look at it on each card.
- **GOV.UK Design System, summary list** (https://design-system.service.gov.uk/components/summary-list/): key facts as
  label and value rows, with a Change link on a row where it can be changed; not for data that is really a table.
  Taken: one student and one registration show their facts as a label and value list, with the actions beside it.
- **GOV.UK Design System, task list** (https://design-system.service.gov.uk/components/task-list): a list of steps,
  each with its status, to show what is left to do. Taken: the Home screen's First steps as numbered rows; done
  marks are left for later because the app does not record them today.

## R17. Admin lists and dashboard (module 10)

Read on 2026-12-16 for [modules.md §10](modules.md#10-admin-lists-and-dashboard).

- **Carbon Design System, data table usage** (https://carbondesignsystem.com/components/data-table/usage/): checkboxes
  for picking rows; once a row is picked, a batch action bar appears at the top of the table with the actions for all
  of them, and Cancel or clearing the boxes ends it; row actions go behind one … menu per row (three or more) or stay
  as inline buttons (fewer); up to five toolbar actions; search open on the left under the title; rows of 24, 32,
  40 (default), 48 or 64 px, with the header row the same height. Taken: the bulk bar on Comments to review and
  Donations, one … menu per page row, search and filters in one bar, 40 px rows.
- **Nielsen Norman Group, dashboards and preattentive attributes** (https://www.nngroup.com/articles/dashboards-preattentive/):
  a dashboard is one view to read at a glance with little interaction; show amounts by length and position (bars),
  not by colour; avoid gauges and pies; group by nearness and borders. Taken: the dashboard is one screen, the
  numbers are plain figures, completion rates and the course funnel are bars, and colour only repeats what the words
  say (chips).

## R18. Donate and paper check (module 11)

Read on 2026-12-16 for [modules.md §11](modules.md#11-donate-and-certificate-check).

- **GOV.UK Design System, confirmation pages** (https://design-system.service.gov.uk/patterns/confirmation-pages):
  the outcome goes in a coloured panel at the top with its reference; no links or buttons inside the panel; what
  happens next and onward links go under it; a bookmarked result page should still answer. Taken: the paper check
  answer is a coloured band with the outcome in words, the printed facts and "compare with the paper you hold" under it,
  and a field to check another code below that; `/check/{code}` stays a page anyone can reopen from the QR.
- **Slice 009 research, R3 to R7 and R10** (`specs/009-donations-goals-about/research.md`): one `upi://` link on
  Android, one button per app on an iPhone, the QR drawn dark on white and folded on phones, Copy for the UPI ID,
  suggested amounts from Site settings, and a supporters wall that never shows an amount. Taken as they are: Sutra
  changes only the layout around them.

## R19. Polish round: covers, states, motion and the shared sign-in (round 3)

Read on 2026-12-20 for [modules.md §12](modules.md#12-polish-round-covers-states-motion-and-the-shared-sign-in).

- **Repo facts.** Every course has a required 16:9 cover of at least 1600 by 900 pixels with its own alt text
  (`apps/api/courses/models.py`, `CoursePage.cover`); learning paths have an optional cover; teachers have an optional
  photo; videos have posters. The web kit already has `Skeleton`, `EmptyState` and line illustrations
  (`apps/web/src/components/ui/`). Slice 026g is live: sign-in by a 6-digit email code with no password, an optional
  password on sign-up, and a plain "Sign in to {site}" page for our other sites (`specs/026g-shared-sign-in/spec.md`,
  `messages/en.json` `auth.login.emailCode`, `auth.site.*`). Taken: covers drawn as real 16:9 pictures, and the three
  sign-in screens brought in line with 026g.
- **Nielsen Norman Group, skeleton screens** (https://nngroup.com/articles/skeleton-screens/): skeletons for whole-page
  loads of under about 10 seconds, a spinner for one module, nothing for loads under 1 second; the skeleton mirrors the
  real layout (image blocks, title lines), not just a frame; a gentle shimmer at most. Taken: the states screen.
- **Nielsen Norman Group, passwordless accounts** (https://www.nngroup.com/articles/passwordless-accounts/): don't force
  a password but let people add one; set expectations about waiting; emailed codes can land in spam. Taken: code-first
  sign-in, "Add a password (optional)", and a Spam hint on the code screen.
- **Atlassian Design System, applying motion** (https://atlassian.design/foundations/motion/applying-motion): 100 ms
  for presses, 150 ms for hovers and small entrances, 200 to 250 ms for dialogs, 400 ms for page-level; exits shorter
  than entrances; ease-out in, ease-in out; animate only transform and opacity; errors, confirmations and focus with no
  delay. Taken: the depth and motion screen.
