# Validation Record: Donations + Goals/About (Slice 009)

## Summary: success criteria (2026-11-09)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| Roadmap: the UPI intent opens payment apps on Android and iOS / SC-001 | 2 of 2 real devices reach the payment screen with the site's UPI ID | Link format proven by value: `test_upi.py` (exact URI, RFC 3986 encoding, Hindi, iOS schemes, no `am` unless allowed) and `donate.spec.ts` on Android emulation (generic `upi://pay` link visible on load, `href` = the API's link) and iPhone WebKit (Google Pay / PhonePe / Paytm / Other buttons, generic hidden). Real Android: the button opened the payment app (§ External checks); no real iPhone available | ✅ Android · iPhone by emulation only |
| Roadmap: the QR scans correctly / SC-002 | ≥ 3 UPI apps, light + dark, first scan | `upi-donation.test.tsx` rasterises the QR matrix and decodes it with `jsqr` back to the exact link (also with a Hindi payee); 4-module quiet zone, ECC M, never an amount; `donate.spec.ts`: white surface in the dark theme, axe clean. Real: Google Pay scanned the laptop QR in light and dark theme and a ₹1 payment arrived (§ External checks) | ✅ 1 app (≥ 3 not available) |
| SC-003 Donate page → payment screen in ≤ 2 taps | ≤ 2 | 1 tap: the pay button is visible on load on phones (`donate.spec.ts` Android/iPhone) | ✅ |
| SC-004 Budgets: home JS ≤ 150 KB, LCP ≤ 2.0 s, CLS ≤ 0.1 | CI gates | Home, catalog, course, lesson, answers scripts **14 B smaller than `main`** on every page (the `/donate` coming-soon entry left the shell); `/donate` loads the same script set as home. LCP differences within noise (§ Performance). `/donate` added to Lighthouse CI | ✅ (CI decides) |
| SC-005 Report confirms in < 1 s | < 1 s | API test suite: `POST /api/v1/donations/intents/` answers in a few ms per call (21 cases in `test_intents.py`); E2E thank-you appears immediately after Send. No network-bound work on the request (no email, no task) | ✅ |
| SC-006 No public page shows a donor's amount, email or account | 0 | `test_wall.py`: wall entries are exactly `{name, message, month}`; block payload has no amount; `test_intents.py`: the model has no user/email/phone/IP field (field list asserted); `donate.spec.ts`: no "₹" inside the wall | ✅ |
| SC-007 New blocks pass automated a11y and AA contrast, every theme, both languages | 0 violations | `/dev/blocks` and `/hi/dev/blocks` in light and dark with all 32 blocks (axe, `cms-blocks.spec.ts`); axe on `/donate`, `/donate/tell-us`, `/about`; tokens only (`tokens-contrast.test.ts` unchanged) | ✅ |

**Test totals:** API **1,332** pytest, 1 skipped (1,241 before this slice). Web **423** Vitest (390 before). E2E on the
production images (`just verify`): **388 passed, 152 skipped, 0 failed**. Lint, types, i18n, migrations, build and
client drift clean.

## Constitution re-check (after implementation)

| Principle | Result |
|---|---|
| I. API-first | UPI links (generic, iOS per-app, amounts), the prefill rule, goal percentages, wall eligibility and instructor resolution are API output (`donations.upi`, blocks, selectors). The shell `upi` handler only toggles visibility and copies UTM (no API call) |
| II. Vertical slices | Spec → clarify (4) → plan → tasks → analyze (7 fixes) → implement (5 stories, a commit each) → converge (4 tasks) |
| III. Test-first | UPI builder, report validation, review services, wall privacy, admin permissions and audit; QR decode; E2E per story |
| IV. Bilingual, structured | All labels en + hi; Donate and About seeded in both languages; five new blocks, one component each |
| V. Premium, accessible, fast | Tokens (white QR surface documented as the one exception); progressbars with `aria-valuetext`; status as text; 44 px targets; zero client JS added to home, CMS blocks or the shell; one island on `/donate/tell-us` only (guard test) |
| VI. Secure and private | Reports anonymous (no account, contact data or IP); donor text public only after Admin approval; Donations queue Admin-only under the staff 2FA policy; UPI settings changes and every review decision audit-logged (never donor text); 5/hour throttle + bot trap |
| VII. Self-hosted | QR drawn on our server; no gateway, no third-party script; the tunnel exists only during the check |
| VIII. Simplicity | Wagtail snippet queue, the existing copy handler, CSS for touch vs mouse, `uqr` reused; deviations in the plan's Complexity Tracking |
| IX. Automate | `/new-cms-block` ×5, `/new-api-resource`, `just seed-donations`, QR decode test, `lcp-compare` gains `/donate` |

## Quickstart results

| Scenario | Result |
|---|---|
| 1 Donate page (desktop QR, phone pay button, iPhone app buttons, Hindi) | ✅ `donate.spec.ts` desktop, Pixel 7 emulation, iPhone WebKit |
| 2 Copy UPI ID | ✅ clipboard + "Copied" announced |
| 3 "I donated" form (UTM kept, thanks, bad amount, limit) | ✅ `donate.spec.ts` on the CI stack; throttle 429 in `test_intents.py` |
| 4 Donations admin (Admin yes, Editor/Reviewer no, approve → wall) | ✅ `test_admin.py`, `test_wall.py`, `donate.spec.ts` wall |
| 5 Prefill switch | ✅ `test_upi.py`, `test_blocks_009.py`, `upi-donation.test.tsx` (amount links with `am=…00` only when on) |
| 6 No UPI ID | ✅ full card hidden, preview notice, compact card keeps "Ways to give" (`upi-donation.test.tsx`, `test_blocks_009.py`) |
| 7 About (spotlight, logo strip) | ✅ `about.spec.ts`; logo strip in the gallery (see decisions) |
| 8 Home compact card, course and masterclass support card | ✅ `donate.spec.ts`, `cms-home.spec.ts` |

## Known issues and decisions

- **E2E covers the seeded settings only** (UPI ID set, prefill off). Switching Site settings mid-run would race parallel
  tests and ISR caching, so prefill-on and no-UPI-ID rendering are covered by render and API tests.
- **Throttle raised only for dev and CI E2E** (`donation` 500/hour in `config/settings/{dev,ci}.py`): every E2E report
  comes from one IP. Production and unit tests keep 5/hour.
- **Seeds never invent** (`cms/seed_content.py` rule): the goal starts at ₹0 raised (the tasks first said ₹12,500), and
  About has **no partner strip** (FR-020 listed one): Editors add block #30 with real partners (T042).
- **API error messages are English only** (T040): the API has no translation catalogue yet, and the web never shows API
  error text; it shows its own en/hi message per field.
- **The "I donated" link is a plain `<a>`**: Next's `Link` navigates to its own `href` prop and ignored the UTM tags the
  shell script adds. Found by E2E.
- **Local E2E needs a router for browser writes**: `next start` (`just e2e`) doesn't route `/api`; the CI-like stack
  does. Recorded in CLAUDE.md.
- **Bug found by mypy and fixed:** a serializer field named `fields` shadowed DRF's `Serializer.fields`.

## External checks by the owner

2026-11-09, owner, through `just share-tunnel` (production build, the owner's real UPI ID in Site settings, prefill off):

| Check | Result |
|---|---|
| Laptop QR, light theme, Google Pay (Android) | ✅ payment screen with the site's UPI ID; a real ₹1 payment from another account arrived |
| Laptop QR, dark theme, Google Pay | ✅ scans |
| Android "Pay with UPI app" | ✅ opens the payment app. Google Pay shows no payment screen when the phone's own account owns the UPI ID (paying yourself), not a site fault |
| Other UPI apps (PhonePe, Paytm…) | Not available to the owner; QR decode is proven by `jsqr` in `upi-donation.test.tsx` |
| iPhone app buttons | No iPhone available; WebKit emulation in `donate.spec.ts` only |
| Prefill on, amount buttons | Not checked on a device (render and API tests only) |

The tunnel and the CI stack were removed afterwards (`just share-tunnel down`), so the real UPI ID was never stored
outside that throwaway stack.

**Found: very old phone browsers show the site unstyled.** The owner's old Android phone rendered the page as plain
HTML while other phones were fine. The server sends the full CSS inline (checked with an Android user agent through the
tunnel), so the browser ignores it: Tailwind v4 needs Chrome 111+ / Safari 16.4+ (`@layer`, `oklch`, `color-mix`).
Payment still works there. Not specific to this slice; a decision for a later slice (legacy fallback styles or an
accepted browser floor).

## Performance

`just lcp-compare main` on the Windows dev PC (production builds, real throttling, median of 3; advisory locally, CI on
Linux decides). Gaps under 400 ms are noise on this machine.

| Page | main LCP | this tree LCP | Scripts main → tree |
|---|---|---|---|
| `/` | 1,163 ms | 1,013 ms | 155,982 → 155,968 B |
| `/hi` | 1,549 ms | 1,405 ms | 155,982 → 155,968 B |
| `/courses` | 1,247 ms | 1,248 ms | 155,982 → 155,968 B |
| `/hi/courses` | 1,368 ms | 1,388 ms | 155,982 → 155,968 B |
| `/courses/algebra-basics` | 1,005 ms | 996 ms | 162,882 → 162,868 B |
| `/courses/algebra-basics/what-is-a-variable` | 934 ms | 907 ms | 182,332 → 182,318 B |
| `/answers` | 1,099 ms | 1,115 ms | 155,982 → 155,968 B |
| `/answers/demo-q01` | 1,009 ms | 1,059 ms | 170,832 → 170,818 B |
| `/donate` | 1,020 ms (coming soon) | 1,032 ms | 155,982 → 155,968 B |

## CI

PR #35, `full-ci`: run 42604506200 green on `6d03f9a` (API 18 m 59 s, E2E 2 shards 11 m 32 s + 8 m 25 s, Lighthouse
9 jobs ~4.5 m each incl. the gates, web 1 m 36 s, contract 2 m 20 s; about 85 minutes on the single runner). An
earlier run for the same commit was cancelled by the labelled one. The docs-only wrap-up commit gets its own run.
