# Research: Public Redesign & Home Page (Slice 016)

Format: Decision · Rationale · Alternatives considered. Findings come from the code on branch
`016-public-redesign-home` (based on `docs/shreeji-tutorials`, 2026-11-27).

## R1. Links to `/institute` hide themselves until the page is live

**Decision**: Add a page type `institute.InstitutePage` (a `BasePage` with the normal page block library), the owner of
the already reserved top-level slug `institute` (`RESERVED_SLUG_OWNERS`, like `donate` → `donations.DonatePage`).
`setup_site` and `seed_cms` create it in English as a **draft** with an empty body. The header menu item, the hero's
secondary button and the band's "See Shreeji Tutorials" button point at it with the page chooser.

**Rationale**: `link_payload()` already returns `None` for a page that is not live, so every such link disappears with
no new logic and reappears when the page is published. Publishing fires `page_published` → `revalidate.schedule()`,
so the links return within the revalidation window (FR-013, US3 scenario 5). A live `BasePage` is already served by
`ResolvePageView` and the catch-all web route, so slice 017 needs no route of its own for `/institute`
(program pages under `/institute/programs/…` stay slice 011's route).

**Alternatives considered**: a manual "institute page is live" switch in settings (can drift from reality); special-casing
the `/institute` URL inside `link_payload` (hidden coupling); a minimal web route in this slice (owner chose "hide until
published"); linking to an anchor on the home page (odd on other pages).

## R2. The partner institute's contact is a translatable record in the settings menu

**Decision**: A translatable snippet `institute.PartnerInstitute` (one per language, like `Footer` and
`NavigationMenu`), listed in the admin's Settings group as "Partner institute". Text fields (name, address, WhatsApp
message) are translated with wagtail-localize; numbers and times (WhatsApp, phone, opening and closing time, open days)
are synchronised from English. The site's own `SiteSettings` contact fields are untouched.

**Rationale**: `SiteSettings` is a generic setting with no translation support; Hindi copies of the name, address and
WhatsApp message would need `_hi` columns outside the translation workflow (constitution IV). The snippet pattern is
already proven for site chrome. Spec FR-009 says "Site settings"; the owner-facing meaning ("in the settings area,
apart from the site's own contact") is kept, and FR-009 is worded accordingly.

**Alternatives considered**: `_hi` columns on `SiteSettings` (breaks the translation workflow); reusing the site's
contact fields (owner chose a separate set).

## R3. WhatsApp links are built by the API

**Decision**: `LinkBlock` gains a third target, "WhatsApp chat with the partner institute" (a boolean), exclusive with
page and URL. Its payload is `{label, href: "https://wa.me/<digits>?text=<url-encoded message>", external: true}` from
the `PartnerInstitute` record in the request language, or `None` when no number is set (FR-007, FR-008). The site
payload carries the same `whatsapp_href` for the footer.

**Rationale**: business data (the number and message) stays in the backend (constitution I); the web renders an
ordinary external link, so the existing `Cta` and `CmsLink` components need no new code, and nothing reaches the
client bundle. `wa.me` opens the app on phones and WhatsApp Web on computers (US1 scenario 2).

**Alternatives considered**: editors typing a `wa.me` URL (hard-codes the number, FR-007); a new "WhatsApp button"
block (one more component where a link target suffices).

## R4. The band is composed from existing blocks

**Decision**: Four consecutive blocks with the `accent` theme and tight spacing, in this order: Heading (#3: eyebrow
"Our partner institute", title "Shreeji Tutorials", subtitle: what is taught, where), Stats (#5: 25 · 1000+ · 100%),
Instructor spotlight (#9, grid, chosen: Padmja Dixit, Malay Dixit), CTA banner (#23, simple: title "New batches from
April 2027", buttons "See Shreeji Tutorials" → `InstitutePage`, "WhatsApp us" → WhatsApp target). Exact values:
[contracts/home-composition.md](contracts/home-composition.md).

**Rationale**: FR-005 prefers composition; every block is a server component already budgeted. Adjacent sections with
the same theme and `spacing: none/sm` read as one band.

**Alternatives considered**: a dedicated `PartnerBand` block (kept as the fallback if `/ui-review` finds the four
sections don't read as one; it would then go through `/new-cms-block`).

## R5. Opening hours are stored structured and formatted on the web server

**Decision**: `opens_at` and `closes_at` (times, Asia/Kolkata wall clock) and `open_days` (ISO weekdays 1–7). The API
sends `{opens: "10:00", closes: "20:00", days: [1, 2, 3, 4, 5, 6]}`; a small server-only formatter
(`lib/hours.ts`) renders "10 am – 8 pm · Mon–Sat" / Hindi with `Intl.DateTimeFormat` for `en-IN` and `hi-IN`,
collapsing consecutive days into ranges.

**Rationale**: one stored value, two languages, no free text to translate twice (US2 scenario 2). Formatting is
presentation; it runs on the server, so it ships no JS.

**Alternatives considered**: free-text hours per language (drift between languages); formatting in the API (Django has no
Hindi weekday abbreviations configured; `Intl` has them).

## R6. Navigation changes are data, not client code

**Decision**: The header label comes from the CMS menu item (seeded "Shreeji Tutorials" / Hindi). The phone Menu's order
(Shreeji Tutorials and Donate first) is computed in `SiteShell` (a server component) and passed as data; `MenuSheet` and
`NavLinks` are unchanged. The built-in fallback `PRIMARY_NAV` drops `/institute`, since a static list cannot know
whether the page is live.

**Rationale**: the home JS budget has about 37 B of room (CI ~153,563 of 153,600 B); a re-ordered array is RSC data in
the HTML document, not script bytes.

**Alternatives considered**: sorting inside `MenuSheet` (client code on every page).

## R7. Donation placement reuses slice 009's pieces

**Decision**: The home strip is block #24 `compact`, unchanged (no QR, no amounts: slice 009 contract), at row 10.
Course and masterclass pages keep slice 009's `SupportCard`. The **last lesson** of a course gets a new one-line,
server-only `SupportLine` ("Liked this course? Support free classes" → `/donate`) where the "Next lesson" link would be
(`next === null`). The strip's height is checked against a row of course cards in E2E at 360 and 1280 px.

**Rationale**: the 009 card already ends course pages and is tested; the last lesson is where a Learner actually finishes.
Spec FR-016 and US4 scenario 2 are worded to match.

**Alternatives considered**: replacing the 009 card with the one-line version on course pages (churn without benefit);
a QR in the strip (the compact contract excludes it, and it would grow the strip).

## R8. Measuring Mantine without touching the web app

**Decision**: `scripts/experiments/mantine/measure.sh` creates a throwaway git worktree, installs exact pinned versions
of `@mantine/core` and `@mantine/hooks`, applies one patch per variant, builds, and runs Lighthouse with real throttling
(`lighthouserc.lcp.json`, 5 runs, median) on `/` and `/hi` on the CI stack, like `scripts/lcp-compare.sh`. It reports
script and stylesheet transfer bytes (Lighthouse `resource-summary`), LCP and CLS per variant against the unpatched
base. Variants:

| Variant | What changes |
|---|---|
| A. Everywhere | `MantineProvider` in the locale layout, full `@mantine/core/styles.css` on every page |
| B. Styles only on home | the layered base styles on every page, provider only in route layouts that use Mantine components |
| C. Interactive routes only | provider and styles only in route groups with client UI (`/me`, `/auth`, `/answers/ask`, `/donate/tell-us`); home and CMS pages untouched |

Results go into ADR-0015 ("Mantine on the public site", status Proposed) with the recommendation and the home budget
it needs. `apps/web/package.json` and the app source are unchanged on the branch (FR-022); a CI check keeps it so.

**Rationale**: reproducible numbers by one command (SC-006); the CI stack is the measurement of record (Windows and
this Linux machine are advisory). The CSP already allows inline styles (`style-src 'self' 'unsafe-inline'`), which
Mantine's CSS variables need, so no CSP change is part of any variant.

**Alternatives considered**: estimating from bundle analyser output (no LCP/CLS, compresses differently); adding Mantine
behind a flag in the app (FR-022).

## R9. Owner facts live in one module used by setup and seeds

**Decision**: `institute/content.py` holds the owner's facts (`docs/07` § The institute): the partner record (name,
address, WhatsApp 919468739118, 10:00–20:00, open days pending), the two teachers (Instructor snippets, no photos), the
band's text in English and Hindi. `setup_site` (production) and `seed_cms` (dev/CI) both call it; the seed's home body
replaces the institute CTA banner with the band and follows FR-001's order.

**Rationale**: these are real facts given by the owner, not invented claims (slice 009 rule), so production may carry
them; one module keeps them identical everywhere. Open days stay empty until the owner confirms them, and the
formatter then shows times only.

**Alternatives considered**: production content typed by hand in the admin (slow, error-prone); dev-only seeds (production
home would lack the band).

## R10. Home composition details

**Decision**: The default composition follows FR-001. Two judgement calls: the old "Why learn with us" feature grid is
not part of FR-001 and is dropped from the default; row 9 shows Testimonials only, because the instructor spotlight would
repeat the band's two teachers. Blocks with nothing to show (course carousel, path showcase, Q&A highlights,
testimonials, continue learning) render nothing; a test pins this for each.

**Rationale**: FR-001 is the owner-approved order; duplicates weaken the band.

**Alternatives considered**: keeping the feature grid (not in the approved order; the Owner can add it back in the CMS).

## R11. Performance budget

**Decision**: No new client component, dependency, global provider or shell-script handler. Changes on the home page are
server HTML (four blocks, footer contact) and RSC data (menu order). Expected home script bytes: unchanged; LCP element
stays the hero headline (the band is below the fold); CLS unaffected (no late content above the fold).

**Rationale**: constitution V and FR-024 with about 37 B of room.

**Alternatives considered**: none that add client code fit the budget.
