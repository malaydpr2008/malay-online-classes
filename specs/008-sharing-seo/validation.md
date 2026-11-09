# Validation Record: Sharing & SEO (Slice 008)

## Summary: success criteria (2026-11-09)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| Roadmap: previews validate in the Facebook Sharing Debugger and WhatsApp / SC-001 | Every public page type, en + hi: title, description, 1200×630 image, no errors | Over the **public tunnel URL** with the `facebookexternalhit/1.1` and `WhatsApp/2.23` user agents (`seo.spec.ts`, 22 page/language cases): `og:title`, `og:description`, `og:url` = canonical, absolute HTTPS `og:image` answering 200 `image/jpeg` with `og:image:width/height` 1200/630 and alt, `twitter:card`, all inside `<head>`. Hindi pages carry Hindi titles and Hindi cards. Facebook Sharing Debugger and WhatsApp checked by the owner (§ External checks) | ✅ |
| Roadmap: the Rich Results test passes / SC-002 | Course (+FAQ), Video, Breadcrumb detected, 0 errors | `jsonld.test.ts` (10) and `seo.spec.ts` over the public URL: Course + Breadcrumb on the course, VideoObject (thumbnail, upload date, ISO duration, embed URL, key moments) + Breadcrumb on video lesson, masterclass and Question, EducationalOrganization + WebSite on home, at most one FAQPage per page, every breadcrumb ending at the page's canonical URL. Google's Rich Results test: Breadcrumbs + Videos valid, 0 errors (§ External checks) | ✅ |
| SC-003 Lighthouse SEO ≥ 90 | Hard gate in CI | `categories:seo` is now `error` in `lighthouserc.json`; robots.txt allows crawling in CI builds (the slice 000 cause of 66). All 9 Lighthouse pages passed the gate on PR #30 (§ CI) | ✅ |
| SC-004 Share to WhatsApp in ≤ 2 taps | 2 | Share → WhatsApp (desktop popover); phones: Share → the device sheet. `share.spec.ts` | ✅ |
| SC-005 Budgets: home JS unchanged; course/lesson ≤ 5 % slower | Home ≤ 153,600 B | Home and catalog scripts **byte-identical to `main`** (same content-hashed files); LCP differences within run-to-run noise (§ Performance). The share island loads only on the five content routes | ✅ (CI decides) |
| SC-006 Card ready < 1 s, cached afterwards | < 1 s | First render **14–81 ms**, 18–42 KB (`just og-check`, 12 cards en + hi); later requests are a static file from Caddy (`seo.spec.ts`: `server: Caddy`, ETag, immutable) | ✅ |
| SC-007 Sitemap URLs: 200, indexable, self-canonical; nothing private | 100 % / 0 | Public tunnel run: every URL in every sitemap file answered 200 with a self canonical and no noindex. `test_sitemap.py`: drafts, unpublished, non-public courses, unplayable/hidden lessons, noindex pages and Hindi fallbacks never listed; paged at 40,000 | ✅ |
| SC-008 A published title change reaches the preview | Same time as the page | The card URL carries a hash of what it draws: a new title gives a new URL and the old one 301s to it (`test_seo_payloads.py`, `test_og_view.py`); sitemaps are read with the `cms` cache tag like pages | ✅ |

**Test totals:** API **1,241** pytest, 1 skipped (1,179 before this slice; the skip is the Hindi golden-image test on the
Windows host, which has no libraqm: it runs in the API container and in CI, where `REQUIRE_RAQM=true` makes a skip a
failure). Web **390** Vitest. E2E on the production images (`just verify`): **365 passed, 131 skipped, 0 failed**.
Lint, types, i18n, migrations, build and client drift clean.

## Constitution re-check (after implementation)

| Principle | Result |
|---|---|
| I. API-first | Which image a page uses, card drawing, sitemap visibility and share validation are the API's (`sharing/`). The web renders head tags, JSON-LD and XML from API data |
| II. Vertical slices | Spec → clarify (3) → plan → tasks → analyze (5 fixes) → implement (5 stories, a commit each) → converge (2 tasks) |
| III. Test-first | Cards, render, image route, sitemap, share events, report, schema contract; head/JSON-LD/robots/sitemap/share builders; E2E per story |
| IV. Bilingual, structured | Cards, share messages, labels and JSON-LD in en + hi; Hindi shaping proven by a golden image |
| V. Premium, accessible, fast | Tokens; native popover (Esc, focus return); axe clean on the open sheet; 44 px targets (UI review fixed the link field); no JS on home, catalog, CMS blocks or the shell |
| VI. Secure and private | ShareEvent stores no user, IP, user agent or URL (test asserts the field list); throttle 30/min; report Admin-only under the staff 2FA policy; indexing off unless a build turns it on |
| VII. Self-hosted | Cards drawn and cached on our server; one apt package (`libraqm0`); the tunnel exists only during a check |
| VIII. Simplicity | Pillow + Raqm instead of a headless browser; static files after the first draw; one table |
| IX. Automate | `just og-check`, `just share-tunnel`; Lighthouse SEO assertion; sitemap E2E walks every URL |

## Quickstart results

| Scenario | Result |
|---|---|
| 1 Cards (en + hi, title change → new URL) | ✅ dev stack + tests; screenshots reviewed (Hindi shaping correct) |
| 2 Share sheet (UTM, copy, start-at) | ✅ `share.spec.ts` desktop + mobile; UI review at 360 px (hi, dark) and 1280 px |
| 3 Shares report (Admin yes, Editor no) | ✅ `test_report.py` |
| 4 Robots / sitemap | ✅ dev shows `Disallow: /` + `X-Robots-Tag`; CI image and tunnel show the real rules and sitemap |
| 5 Structured data | ✅ `seo.spec.ts` per page type, en + hi |
| 6 External validation | ✅ Facebook Debugger, WhatsApp, Rich Results by the owner (§ External checks) |
| 7 Budgets | ✅ `just lcp-compare` (§ Performance) |

## Known issues and decisions

- **Cards are drawn by the API, not `next/og`** (research R1): satori mis-shapes Hindi (spike images). Recorded in the
  plan's Complexity Tracking and `docs/05`.
- **Card badges** are an en/hi table in `sharing/cards.py`, not gettext (the API has no `.po` catalogues; emails use
  per-language templates too).
- **Bugs found while validating, fixed:** Caddy never served drawn cards from disk (a named matcher ranks below a path
  matcher, and `file` needs a root: T044/T045); robots.txt in the standalone image ignored the build switch because it
  renders at runtime (now inlined through `next.config` `env`); the noindex header on `/_next/` assets added 33 B per
  script on non-indexed builds (now pages only).
- **Tunnel specifics:** Cloudflare quick tunnels put a managed "content signals" block in front of robots.txt and
  replace the `Server` header (the card-cache E2E expects `Caddy`, so it fails only behind the tunnel). Neither applies
  to the production tunnel, which uses our own config (slice 014).
- **Seed data:** the demo Algebra cover is a plain navy image, so its card shows an empty framed picture; real covers fill it.
- `fb:app_id` is emitted only when `NEXT_PUBLIC_FB_APP_ID` is set; without it the Facebook Debugger shows one warning (SC-001 allows it).

## External checks by the owner (2026-11-09, quick tunnel)

| Check | Page | Result |
|---|---|---|
| Facebook Sharing Debugger | `/paths/first-steps` | ✅ 200, canonical = fetched URL, branded card (1200×630) with title and description. One warning, `fb:app_id` missing: expected until a Facebook app exists (optional `NEXT_PUBLIC_FB_APP_ID`) |
| WhatsApp | `/legal/privacy` | ✅ preview with card and title. The description is the site default because the seeded legal page has no search description (editors can add one) |
| Google Rich Results test | video page | ✅ **Breadcrumbs: 1 valid item, Videos: 1 valid item, 0 errors.** The test also says "URL is not available to Google / crawl failed": Cloudflare quick tunnels add `X-Robots-Tag: none` to every response (checked: the same page straight from our server on :8090 has no such header and robots.txt allows Googlebot). Not our site; it does not apply to the production tunnel |

## Owed

- Repeat the three checks on the real domain after go-live (slice 014, also: submit the sitemap in the search
  consoles, add the `/og/*` route to the production Caddyfile). Expect the Rich Results crawl line to pass there.

## Performance

`just lcp-compare main` on the Windows dev PC (production builds, real throttling, median of 3; advisory locally, CI on
Linux decides). The +264 B first measured on every page was the `X-Robots-Tag` header (8 scripts × 33 B) in a
non-indexed build, not code: the scripts' content hashes are identical to `main`, and the header now skips `/_next/`.

| Page | main LCP | this tree LCP | Scripts main → tree |
|---|---|---|---|
| `/` | 1,059 ms | 1,111 ms | 155,982 B → same files |
| `/hi` | 1,455 ms | 1,392 ms | same files |
| `/courses` | 1,240 ms | 1,242 ms | same files |
| `/hi/courses` | 1,329 ms | 1,321 ms | same files |
| `/courses/algebra-basics` | 1,029 ms | 861 ms | 161,655 → 163,179 B (share island) |
| `/courses/algebra-basics/what-is-a-variable` | 1,011 ms | 1,023 ms | 180,161 → 182,728 B (share island) |
| `/answers` | 925 ms | 1,070 ms | same files |
| `/answers/demo-q01` | 1,015 ms | 1,027 ms | 169,838 → 171,228 B (share island) |

(Content-page script figures include the 33 B/script header of that run.) The share island adds about 1.4 KB on the
pages that render a Share button.

## CI

PR #30, run 42541506129 (`full-ci`, self-hosted `dev-pc`), head `6d183fd`: **all green**, 75 min wall clock
(jobs queue one at a time). An earlier run on the same commit was cancelled by the label's run (concurrency group).

| Job | Time |
|---|---|
| API · lint, types, migrations, tests, schema (`REQUIRE_RAQM=true`, golden image ran) | 16m39s |
| Web · lint, format, types, unit tests, i18n, build | 1m36s |
| Contract · generated client is up to date | 1m19s |
| E2E · Playwright 1/2 · 2/2 | 9m45s · 6m16s |
| Lighthouse × 9 (en, hi, catalog-en/hi, course-landing, video-lesson, masterclass, answers, question): SEO `error` gate, JS budget, real-throttling LCP | 4m08s – 4m38s each |
