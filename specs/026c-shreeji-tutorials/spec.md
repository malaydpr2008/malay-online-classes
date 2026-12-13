# Feature Specification: Vidya Setu becomes Shreeji Tutorials (Slice 026c)

**Feature Branch**: `claude/dazzling-johnson-c1xb9k` (this session's branch; the spec folder is `026c-shreeji-tutorials`)

**Created**: 2026-12-13

**Status**: Clarified (2026-12-13); waiting for the owner's approval of the plan

**Input**: owner, 2026-12-13: "We are moving our Vidya Setu under Shreeji Tutorials and also change the name to Shreeji
Tutorials. Everything will be done under Shreeji Tutorials and the Shreeji Tutorials page will handle all these Vidya Setu
ideas." Decisions: ADR-0020, ADR-0021, `docs/12-prd.md` R7 and R20 to R22 and §5, `docs/11-vidya-setu.md` V15 to V18.

**Who uses it**: everybody who uses the institute service today (heads, front desk, page managers, teachers, students,
parents, visitors who register), the owner (approvals, totals) and people who scan an old slip or open an old link.

**Not in this slice**: child institutes designing pages from blocks and their sub-galleries (slice 026d; only their
addresses are reserved here); the screens the owner finds hard (026b); coins (027); renaming code, tables or API paths
(ADR-0020 point 4).

## Clarifications

### Session 2026-12-13
- Q: Which page is Shreeji's own centre page: the brand page `/institute`, or a separate `/institute/{its slug}`? → A: **The
  brand page `/institute`.** Its Register entry opens Shreeji's registration form at `/institute/register`, and
  `/institute/{Shreeji's slug}` (and the old `/institutes/{Shreeji's slug}`) redirect to `/institute`.
- Q: The address word for the work area? → A: **`/institute/work`.**
- Q: The Hindi name? → A: **Keep it in English:** "Shreeji Tutorials" in Latin letters on Hindi pages, PDFs and messages too,
  as a brand name (PRD Q5 closed).

## The change in one picture

| Today (Vidya Setu) | After 026c (Shreeji Tutorials) |
|---|---|
| `/vidya-setu` (what the service is, for institutes) | `/institute/for-institutes` |
| `/setu` (my institutes and applications) | `/institute/work` |
| `/setu/{slug}/…` (the work area: overview, people, details, records, courses, registrations, students, form, page, documents, today, batches) | `/institute/work/{slug}/…` (same parts, same names after the slug) |
| `/setu/apply`, `/setu/apply/{slug}` | `/institute/apply`, `/institute/apply/{slug}` |
| `/setu/invite/{token}` | `/institute/invite/{token}` |
| `/setu/join`, `/setu/join/{code}` (the slip's QR) | `/institute/join`, `/institute/join/{code}` |
| `/setu/my/{id}` (correct my registration) | `/institute/my/{id}` |
| `/institutes/{slug}` (an institute's public page with its form) | `/institute/{slug}` (a child institute) |
| `/institutes/{Shreeji's slug}` (Shreeji's own service page) | `/institute` (the brand page); its form at `/institute/register` |
| `/institute` (the Shreeji Tutorials page) | `/institute`, now also the door to all of the above |
| `/institute/gallery` (Shreeji's gallery) | unchanged; `/institute/gallery/{slug}` reserved for 026d |
| `/check/{code}` (is this paper real?) | unchanged |

Hindi addresses keep the `/hi` prefix as today (`/hi/institute/work`, …).

## User Scenarios & Testing *(mandatory)*

### User Story 1 · One name everywhere (Priority: P1)
Whoever uses the institute service reads **Shreeji Tutorials** (in Latin letters in both languages) where they read "Vidya Setu":
the picture menu and phone Menu, page titles and intros, buttons, the staff menu item and its pages, Telegram messages
(codes, approvals, alerts), emails, printed and downloaded PDFs (forms, slips, receipts, letters, cards, attendance
sheets) and the invitation text shared on WhatsApp.

**Why this priority**: it is the owner's decision itself and what every person notices first.

**Independent Test**: switch both languages, walk every page of the service, receive each kind of Telegram message and
email in dev, print each PDF kind, open the staff menu: the old name appears nowhere; an automatic check over every text
source finds it nowhere.

**Acceptance Scenarios**:
1. **Given** a signed-in head, **When** they open the picture menu or the phone Menu, **Then** the entry reads "Shreeji
   Tutorials" in both languages and opens `/institute/work`.
2. **Given** a head who asks for a sign-in code, **When** the bot sends it, **Then** the message names Shreeji Tutorials in
   the head's language.
3. **Given** the owner in the staff workspace, **When** they open the menu, **Then** the item formerly "Vidya Setu" reads
   "Shreeji Tutorials" and leads to the same screens.
4. **Given** any PDF the service makes, **When** it is printed, **Then** it carries no "Vidya Setu" (institute names and
   letterheads stay as the institute entered them).
5. **Given** the text sources (website messages in both languages, bot and email texts, PDF and email templates, staff
   pages), **When** the automatic check runs, **Then** it finds "Vidya Setu" and "विद्या सेतु" nowhere (words such as
   "विद्यार्थी" are not matches).

---

### User Story 2 · The Shreeji Tutorials page is the door (Priority: P1)
A visitor or member who opens `/institute` finds, besides what editors put on the page, clear ways in: **Register for a
course**, **I have a joining slip** (enter the code), **My student, parent and staff place** ("My Shreeji Tutorials", which shows each person what the
service holds for them: their institutes, applications and connected students). Each opens the matching page under `/institute/…`. The rest of the
page (editors' blocks, gallery row, WhatsApp button) is unchanged.

**Why this priority**: the owner said the Shreeji Tutorials page handles everything; without the door the new addresses
are reachable only by link.

**Independent Test**: from the home page, open Shreeji Tutorials in the menu, then reach each of the three entries in at
most two more taps on a 360 px phone, in both languages, signed out and signed in.

**Acceptance Scenarios**:
1. **Given** a visitor (signed out) on `/institute`, **When** they choose Register, **Then** they reach Shreeji Tutorials'
   registration form at `/institute/register` (signing in first where the form needs an account, as today).
2. **Given** a parent with a slip, **When** they choose "I have a joining slip" on `/institute`, **Then** they reach
   `/institute/join` and can enter the code.
3. **Given** any person on `/institute`, **When** they choose "My Shreeji Tutorials", **Then** `/institute/work` opens
   (after sign-in): staff see their institute (straight in when there is one), parents and students their connected
   students, others an empty state that points to Register and the slip.
4. **Given** any of these entries, **When** the page is drawn, **Then** what is shown comes from what the API says about
   the person (roles, connected students); the website decides nothing itself.

---

### User Story 3 · Old links keep working (Priority: P1)
Everything printed or sent before the change keeps working: the QR on a joining slip (`/setu/join/{code}`), invitation
links, links in Telegram messages and emails, bookmarks of the work area and the public pages of institutes. Each old
address leads, in one step, to its new address in the same language, with its query kept.

**Why this priority**: Shreeji prints slips for the April admissions; a dead QR on paper can't be fixed later.

**Independent Test**: for every old address pattern in the table above (with and without `/hi`, with a query), the answer
is a single permanent redirect to the new address, which then opens normally.

**Acceptance Scenarios**:
1. **Given** a slip printed before the change, **When** a parent scans its QR, **Then** they land on
   `/institute/join/{code}` with the code filled in.
2. **Given** an old work-area bookmark `/hi/setu/{slug}/students?q=12`, **When** it is opened, **Then** one permanent
   redirect leads to `/hi/institute/work/{slug}/students?q=12`.
3. **Given** `/institutes/{slug}` of an institute whose page is public, **When** it is opened, **Then** it redirects once
   to `/institute/{slug}`; for an institute whose page isn't public, the new address answers "not found" exactly as the
   old one did.
4. **Given** search engines, **When** they meet old addresses, **Then** the redirects are permanent, the sitemap lists
   only new addresses, and `/institute/for-institutes` stays hidden from search as `/vidya-setu` was.

---

### User Story 4 · One set of names under /institute (Priority: P2)
Names under `/institute/` are shared by three kinds of things: words the service reserves, institutes' own short names
(slugs) and pages that editors create under the Shreeji Tutorials page. None can take another's name, so no page ever
hides another.

**Why this priority**: without it an editor's page or an institute named "work" or "gallery" would break the door.

**Independent Test**: try to create, under the Shreeji Tutorials page, a page whose slug is a reserved word or an existing
institute's slug, and try to open or rename an institute with a reserved word or an existing page's slug: each is refused
with a plain message in both languages.

**Acceptance Scenarios**:
1. **Given** an editor in the CMS, **When** they create a child page of Shreeji Tutorials with slug `work`, **Then** the
   form refuses it and says why.
2. **Given** the owner or a head, **When** an institute's short name would be `gallery`, `join` or the slug of an editor's
   page under `/institute`, **Then** it is refused and says why.
3. **Given** existing data, **When** the slice goes live, **Then** a check lists any existing institute slug or page slug
   that collides (expected: none), before the new addresses are served.

---

### User Story 5 · Nothing breaks inside (Priority: P1)
Every page, permission and rule of slices 024 to 026a works exactly as before at its new address: institutes stay apart
(a person of another institute gets "not found" at every new address), heads still need Telegram and a code, documents and
attendance behave as before, pages fit a 360 px phone, and every step is reached from the menu.

**Independent Test**: the existing automatic walks (every address as a person of another institute; the end-to-end walks
of 024 to 026a) pass, started from the new menu entries and addresses.

**Acceptance Scenarios**:
1. **Given** a person of institute A, **When** they open any new address of institute B, **Then** they get "not found".
2. **Given** the end-to-end walks of slices 024 to 026a, **When** they start from the renamed menu entries, **Then** they
   pass unchanged in what they check.

### Edge Cases
- A slip code typed by hand on `/setu/join` (old page open in a browser tab): the old page redirects first, so the
  code is entered on the new page; nothing is lost because nothing was sent.
- An institute slug that equals a reserved word already exists in production: the deploy check reports it and alerts the
  owner; meanwhile the reserved word wins, so that institute's public page is unreachable until the owner renames it (the
  rename keeps the record; old addresses still redirect). FR-012.
- An editor page under `/institute` whose slug equals an institute's slug already exists: reported the same way.
- `/institute/{slug}` for an unknown slug, a paused institute or one without a public page: "not found", as before.
- An old address with a trailing slash or upper-case letters: handled as the site handles them today, then redirected once
  (never a chain of two redirects).
- Old Telegram buttons and email links carry the language prefix of the person: kept.
- Shreeji's own service page: the brand page `/institute` is it (clarified). `/institute/{Shreeji's slug}` and the old
  `/institutes/{Shreeji's slug}` redirect to `/institute`; Shreeji's form is at `/institute/register`. While no institute
  is marked as the brand's own centre (e.g. a fresh dev database), `/institute/register` answers "not found" and the
  Register entry is hidden.
- The brand page is a draft (never published): the door entries are hidden with it, but `/institute/work` and the other
  service pages work, as `/setu` did.

## Requirements *(mandatory)*

### Functional Requirements

**Name (US1)**
- **FR-001**: Every text people see from the institute service MUST say "Shreeji Tutorials", in Latin letters in both
  languages (owner: a brand name), where it said "Vidya Setu" / "विद्या सेतु": website pages and menus, the staff
  workspace, Telegram messages, emails, PDFs and shareable invitation texts.
- **FR-002**: Wording MUST read naturally for the brand-and-centre idea (ADR-0021): applying means "open an institute with
  Shreeji Tutorials", approval means "welcome to Shreeji Tutorials", a paused institute is "paused in Shreeji Tutorials".
  Texts stay plain and short (026a: intros at most 120 letters, 16 px buttons) and both languages change together.
- **FR-003**: An automatic check MUST fail when "Vidya Setu" or "विद्या सेतु" appears in any text source people can see
  (website messages, bot and email texts, PDF and email templates, staff screens). History (specs, validation files of
  slices 024 to 026a, ADRs, migrations, code comments and internal names such as `setu`) is out of its scope.
- **FR-004**: The staff menu item MUST read "Shreeji Tutorials" and keep its permission and screens.

**Addresses (US2, US3, US4)**
- **FR-005**: The service's pages MUST be served at the new addresses in "The change in one picture", in both languages,
  with the same content, rules and permissions as at the old ones.
- **FR-006**: Every old address (`/vidya-setu`, `/setu` and everything under it, `/institutes/{slug}`), with or without the
  `/hi` prefix, MUST answer with exactly one permanent redirect to its new address, keeping the language and the query.
- **FR-007**: Every link the system makes MUST use the new addresses: in Telegram messages, emails, invitation links,
  the QR and printed address on slips and other PDFs, the staff workspace (e.g. "public page" links), the sitemap and the
  website's own links and menus.
- **FR-008**: `/institute/for-institutes` MUST stay hidden from search engines as `/vidya-setu` was (until slice 031); the
  public pages of institutes keep their current search visibility; the sitemap lists new addresses only.
- **FR-009**: The Shreeji Tutorials page `/institute` MUST show entries to: registration (only while the centre takes
  registrations, as the API says), joining with a slip code, and "My Shreeji Tutorials" (the place for staff, students
  and parents, which shows each person what the API says about them). The editors' own content on the page stays theirs.
- **FR-010**: The picture menu and phone Menu entry for the service MUST read "Shreeji Tutorials" and open
  `/institute/work` (with 026a's "straight in when there is one institute and nothing else" kept).
- **FR-011**: Names directly under `/institute/` MUST be one namespace: the reserved words (`gallery`, `work`, `apply`,
  `invite`, `join`, `my`, `for-institutes`, and for later slices `events`, `news`, `centres`, `register`), institute slugs
  and slugs of pages under the Shreeji Tutorials page. Creating or renaming any of them MUST be refused when the name is
  taken by another kind, with a message in both languages.
- **FR-012**: A check MUST report every existing collision between institute slugs, page slugs under `/institute` and
  reserved words, at every deploy, and alert the owner when one exists. While one exists, a reserved word wins over an
  editor's page, which wins over an institute's page, so the door and the gallery never break (research R6).
- **FR-018**: One institute of the service MUST be marked as the brand's own centre (Shreeji Tutorials), by the owner.
  Its public page is the brand page `/institute`: its registration form is served at `/institute/register`, and its
  `/institute/{slug}` redirects to `/institute`. Its service page content (about, hours, teachers, pictures) is not shown
  as a second page; the brand page's content stays the editors'. At most one institute carries the mark.
- **FR-013**: `/institute/gallery/{slug}` MUST be reserved for child institutes' sub-galleries (026d) and answer "not found"
  until then.
- **FR-014**: The old top-level names `setu`, `vidya-setu` and `institutes` MUST stay reserved, so no CMS page can take an
  address that now redirects.

**Unchanged (US5)**
- **FR-015**: Internal names MUST stay: the code module, data, permission and API paths (ADR-0020 point 4). No stored
  record changes, except the owner's centre mark (FR-018, one new field) and where FR-012's check asks the owner to rename
  a colliding slug.
- **FR-016**: Every rule of slices 024 to 026a MUST hold at the new addresses: institutes kept apart (another institute's
  person gets "not found" at every address), the head's Telegram and code, documents never changed, attendance limits,
  no payment details, children's data rules, 360 px without sideways scrolling, every step reachable from the menu.
- **FR-017**: The `/check/{code}` page and the meaning of document QR codes MUST stay unchanged.

### Key Entities
- **Address map**: the pairs (old pattern → new pattern) of "The change in one picture"; the single source for redirects,
  the system's own links and the tests.
- **Reserved name**: a word under `/institute/` that only the service may use (FR-011).
- **Institute slug** and **page slug under `/institute`**: the two kinds of names that share the namespace with the
  reserved names.

## Success Criteria *(mandatory)*

### Measurable Outcomes
- **SC-001**: 0 occurrences of "Vidya Setu" / "विद्या सेतु" in any text people can see, in both languages (automatic check).
- **SC-002**: 100% of old address patterns, in both languages and with a query, reach their new page in exactly one
  redirect; 100% of slips printed before the change still connect a student by their QR.
- **SC-003**: From the home page, a head reaches marking attendance in at most 3 taps on a 360 px phone (026a's target
  kept); a parent reaches "I have a joining slip" in at most 2 taps from `/institute`.
- **SC-004**: 0 addresses of another institute show anything to a person who isn't one of its people (the existing walk,
  over the new addresses).
- **SC-005**: Every end-to-end walk of slices 024 to 026a passes, started from the new menu entries.
- **SC-006**: 0 collisions under `/institute` at go-live (the deploy check reports none); every attempt to create one is
  refused.
- **SC-007**: The site's speed budgets stay met (home page script size, loading and layout stability), with no growth on
  the home page from this slice.

## Assumptions
- The name stays "Shreeji Tutorials" in Latin letters on Hindi pages (owner, 2026-12-13).
- Address words are English in both languages (as all addresses on the site today).
- Production's existing Shreeji institute record is the one marked as the brand's centre (set once at go-live by
  `setup_site` or the owner; the plan decides).
- Shreeji Tutorials' institute record and its people stay as they are; only names shown and addresses change.
- The 026a rule "one institute and nothing else → straight in" moves with the work area to `/institute/work`.
- Redirects are permanent (308 or 301 as the router does for the rest of the site) and never chain.
- E2E specs and unit tests of 024 to 026a are updated to the new addresses; their checks stay the same.

## Dependencies
- 026a (done). ADR-0019 (institutes apart) unchanged; ADR-0020 and ADR-0021 (this change).
- The production deploy runs `setup_site`; the collision check of FR-012 runs there (research R6).
