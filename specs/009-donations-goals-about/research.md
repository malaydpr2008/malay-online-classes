# Research: Donations + Goals/About (Slice 009)

Decisions for `plan.md`. Format follows `specs/000-foundation/research.md`.

## R1 · `/donate` is its own web route over a single `DonatePage`

- **Decision**: add a Wagtail page type `donations.DonatePage` (one per locale, child of the HomePage, slug fixed to
  `donate`, same `body` StreamField and block library as `StandardPage`). The web gets `app/[locale]/donate/page.tsx`
  (ISR, `cms` tag) that reads it through `@/lib/cms` `getPage("/donate")` and renders the `BlockStream`, plus
  `app/[locale]/donate/tell-us/page.tsx` for the "I donated" form. "About" stays a `StandardPage` at `/about` in the
  CMS catch-all route.
- **Rationale**: slice 002 already reserved the slug `donate` for a web route (`cms/paths.py` `RESERVED_SLUGS`), exactly
  like `answers` (`AnswersIndexPage` + `app/[locale]/answers`). A dedicated route lets the form island live next to
  the page without touching the CMS catch-all route, whose entry chunk is also the home page's (002 research R16). The
  page type gives the seed and Editors one obvious "Our goals & donate" page.
- **Alternatives considered**: drop `donate` from the reserved list and use a `StandardPage` (then the form must live
  outside the catch-all anyway, and `app/[locale]/donate/tell-us` beside a catch-all `/donate` relies on fragile route
  precedence); the form as a CMS block (a client component in a block lands in the home bundle).

## R2 · One UPI link builder in the API; the web renders it

- **Decision**: `donations/upi.py` builds every UPI URI from `SiteSettings`:
  `upi://pay?pa={vpa}&pn={payee}&cu=INR&tn={note}[&am={amount}.00]`, with `urllib.parse.quote` (RFC 3986, `%20` for
  spaces, UTF-8 for Hindi, `@` kept literal in `pa`). It returns a `UpiPayload`: `vpa`, `payee_name`, `link` (no
  amount), `qr_text` (= `link`, never with an amount), `prefill_amounts`, `amounts` (each `{rupees, link|null}`), and
  `apps` (iOS per-app links, R3). Blocks #24, the compact card and the site chrome expose this payload; the web never
  builds a UPI URI.
- **Rationale**: constitution I (rules in the backend, shared with the future mobile app); button and QR can never
  disagree (FR-002). NPCI's UPI linking spec defines `pa`, `pn`, `am`, `cu`, `tn`; `mc`/`tr` are merchant-only and are
  omitted for a personal or simple merchant VPA. Amount is sent with two decimals, as apps expect.
- **Alternatives considered**: building links in TypeScript (duplicates the rule for the mobile app); a third-party
  QR/UPI service (privacy, availability, constitution VII).

## R3 · iOS: per-app links, shown by the shell script; Android: one `upi://` link

- **Decision**: the card's HTML always contains the generic "Pay with UPI app" link (`upi://pay?...`) and a hidden list
  of iOS app links built by the API from one table (`donations/upi.py` `IOS_APPS`):
  Google Pay `gpay://upi/pay?<query>`, PhonePe `phonepe://pay?<query>`, Paytm `paytmmp://pay?<query>`, and "Other UPI
  app" = the generic link. A new shell-script handler `upi` (`data-enhance="upi"`) detects iOS
  (`/iP(hone|od|ad)/` in the user agent, or `MacIntel` with touch points > 1 for iPadOS) and swaps the generic button
  for the list. If the script doesn't run, the generic button, QR and Copy still work (spec edge case).
- **Rationale**: Android resolves `upi://` with the system chooser, so one button is best there. iOS has no chooser for a
  scheme several apps claim and opens one of them, so naming apps lets the Donor choose (clarification 2). The schemes
  live in one API table, so a scheme change found during the real-device check is a one-line backend fix.
  The per-app schemes are checked on the owner's iPhone at wrap-up (SC-001) and recorded in `validation.md`.
- **Alternatives considered**: server-side user-agent detection (breaks ISR caching of the page); a client component
  (JS on home and the catalog route); always showing all app buttons (confusing on Android, where `gpay://` etc. are not
  the documented entry points).

## R4 · Phones vs computers without JavaScript

- **Decision**: CSS decides. A Tailwind custom variant `touch:` = `@media (hover: none) and (pointer: coarse)`. On touch
  devices: pay controls visible, QR inside a native `<details>` ("Show QR code") so the page stays short. On other
  devices: QR open and prominent, pay controls hidden (FR-003 allows it).
- **Rationale**: no layout shift (CSS applies before first paint), works in in-app browsers, no JS.
- **Alternatives considered**: `max-width` breakpoints (tablets and small laptops guessed wrong); JS detection.

## R5 · QR rendered on the web server with `uqr`; decoded in a unit test

- **Decision**: the `UpiCard` server component renders `renderSVG(qr_text, { ecc: "M", border: 4 })` from `uqr`
  (already a web dependency, used by the 2FA page) inline: black modules on a white square in every theme (`bg-white`
  is allowed here as a fixed QR surface, documented in the component), fixed `width/height` 220 px (CLS 0),
  `role="img"` with `aria-label` "QR code to pay {payee} by UPI". A Vitest test encodes a sample payload, rasterises the
  module matrix and decodes it with `jsqr` (new **devDependency**, not shipped) back to the exact `qr_text`.
- **Rationale**: no extra client bytes (server component); `uqr` is maintained and dependency-free; error correction M
  tolerates screen glare; the decode test proves "the QR scans correctly" in CI, and the real apps confirm it at
  wrap-up (SC-002).
- **Alternatives considered**: `segno` in the API returning SVG (a new Python dependency for presentation); a PNG
  rendition (blurry when zoomed, extra request).

## R6 · Copy UPI ID reuses the existing `copy` handler

- **Decision**: the UPI ID is rendered as `<code>` inside a wrapper with `data-enhance="copy"`, a hidden
  `[data-copy]` button and a `[data-status]` live region, exactly the code block's contract in `enhance-script.ts`.
  No script change is needed; the button stays hidden without the Clipboard API and the ID stays selectable.
- **Rationale**: reuse; the handler is already tested (`tests/unit/enhance-script.test.ts`).

## R7 · Suggested amounts follow the Admin's prefill switch

- **Decision**: `SiteSettings.upi_prefill_amounts` (default off). Off: amounts render as text hints and `amounts[].link`
  is `null`. On: each amount is a generic `upi://` link with `am=` (on iOS too, where iOS picks the app); the per-app
  iOS buttons carry no amount, so the list stays at four buttons. The QR never carries an amount.
- **Rationale**: clarification 1. Prefilled amounts to personal VPAs are often blocked by UPI apps' risk checks; the
  switch lets the owner turn them on once the VPA is a merchant VPA.
- **Alternatives considered**: per-app amount links (6 amounts × 4 apps = 24 links; noisy).

## R8 · DonationIntent: anonymous, throttled, bot-trapped, flagged

- **Decision**: new app `donations` with `DonationIntent` (data-model.md). `POST /api/v1/donations/intents/` is
  `AllowAny`, `ScopedRateThrottle` scope `donation` = `5/hour` (per IP for Visitors, per user for Learners; the throttle
  key lives only in the Redis cache window, nothing is stored on the row), and a honeypot field `website` that must be
  empty (filled → `400 {"code": "rejected"}`, nothing saved). The row is flagged at creation when the message contains a
  URL-like token or a blocked word (`engagement.profanity` with `SiteSettings.blocked_words`). UTM values come from the
  form page's own query (`utm_source`, `utm_medium`, `utm_campaign`, each ≤ 100 chars); the shell's `upi` handler copies
  the current page's `utm_*` onto the "I donated" link.
- **Rationale**: same throttle pattern as `sharing` (`ScopedRateThrottle`, slice 008) and `suggestion_write`; no
  account link and no contact data (spec FR-015, DPDP purpose limitation). Flagging uses the existing profanity list.
- **Alternatives considered**: CAPTCHA (third-party script, constitution V/VII); requiring sign-in (adds friction to an
  optional thank-you).

## R9 · Admin review in `/cms-admin/` "Donations" (Admin and Super Admin only)

- **Decision**: a Wagtail `SnippetViewSet` over `DonationIntent` (menu "Donations"), like slice 006's queue: list columns
  (date, amount, name, message excerpt, wall choice, flagged, verified, on wall), filters (verified / unverified /
  waiting for wall approval / on wall / flagged), no create. Edit form: `amount` (correction) and read-only donor text.
  Bulk actions "Mark verified", "Approve for wall", "Remove from wall" call `donations.services` (locked read, then save,
  so `django-auditlog` records each change; same as `qa.services`). Permission `donations.review_donationintent`, granted
  to Admin by migration (Super Admin has all). Delete is allowed for Admin (spam), also audited.
- **Rationale**: one admin place for content staff; the staff 2FA policy already guards `/cms-admin/` (ADR-0006).
- **Alternatives considered**: Django `/admin/` (Admins work in `/cms-admin/`); a custom React staff page (YAGNI).

## R10 · Supporters wall = block #35, resolved by the API, refreshed by revalidation

- **Decision**: new block `SupportersWallBlock` (#35: heading, limit 6–60, default 24). Its `get_api_representation`
  returns `entries: [{name, message, month}]` from `donations.selectors.wall()` (opted in, non-empty name, approved,
  newest approval first). `month` is `YYYY-MM` (IST); the web formats it. Allow-listed dict; the amount, ids, UTM and
  verification fields never leave the selector. `DonationIntent` save/delete schedules `cms.revalidate.schedule()`
  only when wall visibility changed, so the wall updates within seconds (FR-019 asks ≤ 1 minute).
- **Rationale**: same shape as block #8 (API-resolved, server-only component, `cms` cache tag).

## R11 · Goal progress: rupees in, paise and percent out

- **Decision**: block #25 stores whole-rupee `target` (≥ 1) and `current` (≥ 0) per goal (Editor-friendly). The API
  representation adds `target_paise`, `current_paise`, `percent` (floor, may exceed 100) and `reached`. The web formats
  with `Intl.NumberFormat("en-IN", {style: "currency", currency: "INR", maximumFractionDigits: 0})` for both locales
  (Indian grouping, Latin digits, as elsewhere on the site), and draws a `<progress>`-like bar: `role="progressbar"`,
  `aria-valuenow` = min(percent, 100), `aria-valuetext` "₹12,500 of ₹50,000 (25 %)".
- **Rationale**: money is paise in every API (CLAUDE.md); the percentage rule lives in the API (constitution I).

## R12 · Instructor spotlight and partner strip

- **Decision**: block #9 `InstructorSpotlightBlock`: `variant` single | grid, `source` chosen | all, `instructors`
  (`SnippetChooserBlock(Instructor)`, ≤ 12), heading. The API resolves cards with the existing
  `courses.api.instructor_ref(full=True)` in the request language (via `translation_key`), skipping missing ones; it
  never returns `user`. Block #30 `LogoStripBlock`: heading, `logos` (2–24) of `{image, alt (required), url (optional)}`,
  renditions `max-160x64` WebP; CSS `grayscale` → colour on `:hover`/`:focus-visible`, colour always under
  `(hover: none)` and `prefers-reduced-motion` drops the transition. Links open in a new tab with `rel="noopener"` and
  a visually hidden "(opens in a new tab)".
- **Rationale**: reuse of slice 003 instructor serialisation (privacy rule already tested); native CSS only.

## R13 · Compact card on home, support card on course pages

- **Decision**: block #24 `variant="compact"` (appeal + pay control on touch devices + "Ways to give" link to `/donate`,
  no QR, no amounts) goes into the default home composition before the FAQ (`cms/seed_content.py`, applies to new
  sites or `just seed-cms --force`). Course landings render a server component `SupportCard` (one line + link to
  `/donate`) after the course content; it needs no data.
- **Rationale**: docs/05 home item 9 and docs/02 course page item 6; both are server HTML with fixed height (no CLS).

## R14 · Real-device acceptance through the tunnel

- **Decision**: at wrap-up, run the production build with a real-looking test VPA set in Site settings, open
  `just share-tunnel`, and the owner checks on an Android phone and an iPhone: generic button, each iOS app button,
  amount prefill on/off, QR scanned from a laptop screen by ≥ 3 apps in light and dark theme. Payments are not
  completed (the app's payment screen showing the right UPI ID and payee is the pass condition). Results go into
  `validation.md`. Tunnel closed afterwards.
- **Rationale**: Playwright cannot open UPI apps; same approach as slice 008's external checks.
