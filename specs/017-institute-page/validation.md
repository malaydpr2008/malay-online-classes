# Validation Record: Shreeji Tutorials Page (Slice 017)

## Summary: success criteria (2026-12-04)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 a parent finds teachers, programs, address, WhatsApp | < 60 s on a phone, en and hi | E2E `institute-page`: all four on the page in the docs/05 order; name, place, subjects, April 2027, WhatsApp and Call on the first 390×844 screen in both languages. Owner signed the page off (2026-12-04); no separate timing was recorded | ✅ |
| SC-002 first screen | name, location, subjects, WhatsApp without scrolling | E2E asserts both hero buttons end within 844 px (en, hi) | ✅ |
| SC-003 budgets | `/institute` LCP ≤ 2.0 s, CLS ≤ 0.1; home JS unchanged | No client code added (server blocks, no shell handler, CSS filter). CI Lighthouse: the new `institute` leg and `en`/`hi` (home JS budget) pass both gates, 3 runs each (§ CI) | ✅ |
| SC-004 no third-party requests | 0 map requests; no player before a tap | E2E request logs: 0 requests to map hosts on `/institute` (en, hi); 0 YouTube requests before Play, nocookie player after | ✅ |
| SC-005 axe | 0 violations, en/hi × light/dark | `ui-a11y` group `institute` (`/institute`, menu open, `/institute/gallery`): passes after one fix (contact `<dl>` structure) | ✅ |
| SC-006 facts only | 0 claims outside docs/07 | `test_composition`: every English text in an allow-list taken from the contract; numbers limited to 25 / 1000 / 100; Hindi has the same blocks and numbers | ✅ |
| SC-007 `/ui-review` + owner sign-off | pass; sign-off before merge | `/ui-review /institute`: pass (§ Route review); owner signed off 2026-12-04 (§ Owner review) | ✅ |

**Test totals:** API pytest **1,645 passed**, 10 skipped, 0 failed (full suite in the dev VM), plus 7 gallery
payload tests added at convergence. New: `institute/tests/test_composition.py`, `test_setup_publish.py`,
`test_directions.py`, `test_consent.py`, `test_gallery.py`, `cms/tests/test_blocks_017.py`, additions to
`test_links.py` and `test_page.py`. Web Vitest **628 passed** (new `institute-blocks.test.tsx`, JSON-LD cases).
E2E: new `institute-page.spec.ts`, `institute-gallery.spec.ts`; rewritten `institute-links.spec.ts`; updated
`home-band`, `footer-institute`, `cms-pages`, `cms-blocks`, `shell`.

## Local E2E run (dev VM + host browser)

The dev VM can't execute binaries from the shared folder (`Bad address`, see Decisions), so the CI-like stack ran
in the VM (`docker compose -p moc-ci … up --build`, with `seed_cms --gallery-sample`) and Playwright ran on the host
through two small port forwarders that keep the CI URLs (`127.0.0.1:8090`, `:8026`).

| Run | Result |
|---|---|
| Full suite, desktop Chromium + mobile WebKit, 2 workers | Chromium: **415 passed**. Failures were environmental: 19 specs call `docker compose exec` for management commands (no docker CLI on the host); mobile WebKit could not launch (host lacks `libavif16`, `libevent`, `libmanette`; needs `sudo`). Two cold-start timeouts (catalog hydration; search index still embedding) passed on rerun |
| Real failures found and fixed | axe `definition-list` in block #28; `/dev/blocks` section ids collided with the gallery's panel ids; block count 32 → 34 |
| Rerun of every affected spec (Chromium) | **242 passed**, 0 failed (240 first time; `seo` sitemap check and `catalog-search` hit a cold-start 404 cache / hydration timeout and passed when rerun) (`ui-a11y`, `cms-blocks`, `catalog-search`, `search-palette`, `institute-*`, `home-band`, `footer-institute`, `cms-home`, `seo`) |

Mobile WebKit and the `desktop-chrome` H.264 project run in GitHub CI (label `full-ci`): § CI.

## Constitution re-check (after implementation)

| Principle | Result |
|---|---|
| I. API-first | WhatsApp, tel and directions links, gallery collections, program labels and counts come from the API; the web renders. No shell-script change |
| II. Vertical slices | specify → clarify (5 owner answers) → plan → tasks → analyze → implement → converge (2 tasks) |
| III. Test-first | Setup publish-once, home upgrade, consent, links, directions, gallery payload and composition covered by pytest; each story has E2E |
| IV. Bilingual, structured | Composition en + hi from one module; new strings in both files; one React component per new block (#28, #36) |
| V. Premium, accessible, fast | Kit and tokens only; axe clean; no client code; Lighthouse leg added |
| VI. Secure, private | Consent tick before a photo showing students saves; flags never in the API; no new third-party origin (CSP unchanged); a live page under an unpublished one is no longer public |
| VII. Self-hosted | No map service; R29 makes production content reproducible through `setup_site` |
| VIII. Simplicity | Reused blocks, tabs/video handlers and the 016 record; filter in CSS; 3 justified deviations (plan) |
| IX. Automate | `seed_cms --gallery-sample` for repeatable gallery checks; `ui-shots` group `institute` |

## Quickstart results per story

| Story | Result |
|---|---|
| US1 parent on a phone | ✅ E2E en/hi: first screen, order, teachers, 5 programs in 2 groups (h3 headings, cards h4), WhatsApp/Call hrefs from the API, floating button phone-only and clear of the last buttons, no-JS links |
| US2 live from real facts | ✅ `test_setup_publish`: fresh → live en + hi; rerun no-op; 016's empty draft filled; edited/unpublished pages untouched; `--force` resets; phone filled only where empty; home upgraded only when no person saved it |
| US3 gallery | ✅ E2E with the sample: 3 tabs (keyboard), filter by program, All restores, film loads only on Play, full page with every item, Hindi labels, no-JS filter |
| US4 visit us | ✅ address, hours per locale, Call, directions (address search) in a new tab, no map requests |
| US5 SEO | ✅ EducationalOrganization + LocalBusiness JSON-LD (unit), FAQPage once, gallery page in the sitemap only when it and `/institute` are live (pytest), `seo.spec` 50/50 |

## Route review (`/ui-review /institute`)

Pass on tokens, rhythm, light/dark, empty states, strings, 360 px (0 px overflow, no target under 44 px in 4
variants), axe, keyboard, labels, reduced motion and performance. Fixed during review: program groups were the same
size as "Programs" (now `h3` via Feature grid `heading_level`); the gallery page repeated "Gallery" under its title.
Open for the owner: teacher cards show names in Latin script on the Hindi page (instructor names are shared across
languages since slice 003) while program cards and FAQ use Devanagari; the third gallery tab wraps at 360 px in Hindi.

## Owner review

**Signed off 2026-12-04** (`/institute`, `/hi/institute` and the gallery with the sample, on the CI stack): the Hindi
texts and the spelling श्रीजी ट्यूटोरियल्स are approved. Decision: teacher names stay in English letters in Hindi
everywhere (program cards, FAQ, the "Films by Malay Dixit" tab), matching the teacher cards; `test_composition`
allows the two names in both languages. No Google Maps share link yet: "Get directions" searches the address until
one is entered in Settings → Partner institute. Merging makes the page live once the server runs `setup_site` (R29).

## Decisions and known issues

- **Directions, not a map** (owner): no embed, no CSP change; address search until a map link is entered.
- **Publish once** (owner): `first_published_at` decides; a later unpublish is the owner's choice and is kept.
- **Home upgrade** (owner: nobody edited it): only when every home revision has no user.
- **A live page under an unpublished page is not public** (`cms.paths.find_live_page`, sitemap): Wagtail itself
  would serve it. Applies site-wide; no existing test depended on the old behaviour.
- **Production never ran 016's content**: deploys don't run `setup_site` (checked on the public API, 2026-12-04).
  Coordination request R29 asks the server to run it after each deploy, and once now (opened 2026-12-04 by
  home-cloud PR #43 after the merge of app PR #10, `141562f`; the number R28 was already taken by a server request).
- **Dev VM can't exec binaries from the shared folder** (`Bad address`): `uv run pytest`, `pnpm exec`, `ruff` fail;
  `python -m pytest`, `node <tool>.js` and a ruff copy in `/tmp` work. `just verify` can't run there as-is; every
  step it runs was run by hand (pytest, ruff, mypy, ESLint, Prettier, tsc, Vitest, i18n, gen-client, E2E). Worth a
  home-cloud note.
- Two migrations per app (field added after the first round): harmless `AlterField` on StreamFields.

## CI

- PR #10 run 47208928864 (`pull_request`): API 32 m 7 s, Web 1 m 30 s, Contract 43 s, all pass; E2E and Lighthouse
  skipped because the `full-ci` label landed after the run started.
- Manual run 47214839236 (`workflow_dispatch` on `017-institute-page`): **every job passed**: API, Web, Contract,
  E2E shards 1–3 (desktop Chromium, Chrome H.264, mobile WebKit) and all 13 Lighthouse legs, including the new
  `institute` leg (simulated gate + real-throttling LCP gate, 3 runs each) and the home `en`/`hi` JS budget.
- PR run 47266755046 (`44d18d2`, names in English letters + sign-off, with `full-ci`): 18 jobs pass. On the first
  attempt E2E shard 1 failed only on `search-palette` SC-005 (dialog open 1,146 / 1,063 ms against 1,000 ms under
  phone throttling; no search code changed since the green run); rerun of the failed jobs passed. Merged as `141562f`.
