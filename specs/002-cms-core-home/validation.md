# Validation Record: CMS Core + Home (Slice 002)

## Summary: success criteria (final, 2026-11-03)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 publish → visible | ≤ 10 s, 100% of E2E runs | `cms-publish.spec.ts`: an Admin (TOTP) edits the home hero in `/cms-admin/` and publishes; a fresh visitor sees it within the **10 s deadline in every local and CI run** (the test fails otherwise). Navigation change via snippet save → visible on another page within 10 s (`cms-pages.spec.ts`). Coalesced Celery task → `POST /cms-revalidate` → `revalidateTag("cms", { expire: 0 })` | ✅ |
| SC-002 Lighthouse mobile ≥ 90; budgets | perf/a11y/BP ≥ 0.9; JS ≤ 153,600 B; CLS ≤ 0.1; LCP ≤ 2.0 s (real throttling) | CI (run 41570695299), seeded CMS home `/` and `/hi`: simulated gate (perf, a11y, best practices ≥ 0.9) **passed**; JS **153,547 B** (53 B headroom); real-throttling LCP **880–923 ms**, performance 0.98–0.99; CLS **0.0004**. (An intermediate build with client islands failed: 155,816 B, perf 0.66 → research R16) | ✅ (JS budget tight) |
| SC-003 Hindi 100% Hindi, Hindi font, no clipping | automated + visual | `cms-home.spec.ts`: `lang="hi"`, every block's heading/label in Devanagari, computed font family *Noto Sans Devanagari*; `/ui-review` screenshots at 360 px (light) and 1280 px (dark): no clipped matras, Devanagari line-height 1.75/1.4 | ✅ |
| SC-004 gallery coverage + a11y | 100% blocks × variants × themes; 0 serious/critical axe | `/dev/blocks`: **17 blocks, 41 variants × 6 themes = 246 samples** (fixtures test enforces every registered block); axe on the gallery (en/hi × light/dark) and the home (en/hi × light/dark): **0 serious/critical** after two fixes it found (prose/focus colours in dark block themes; carousel list semantics) | ✅ |
| SC-005 admin policy + moderation | 100% blocked; editors can't publish | `test_admin_policy.py`: 17 `/cms-admin/` URL families × anonymous / no TOTP / password-only session / non-staff / staff without CMS role / allowed, plus `users/` and `groups/` → 404; `test_moderation.py` (Editor submit → Reviewer approves → live + revalidation); E2E: Editor sees no Publish action | ✅ |
| SC-006 preview | ≤ 3 s; expired/invalid never show drafts | `test_preview.py` (valid, Hindi, expired > 1 h, forged, wrong content type, no-store); `cms-preview.spec.ts`: draft rendered within the asserted **3 s**, `noindex`, public page unchanged | ✅ |
| SC-007 new page in < 15 min | quickstart walk-through | Steps verified piecewise by automation (page creation, localize translation flow `test_translation.py`, publish, nav); a timed manual walk-through by the Maintainer is still to do | ⚠️ manual timing pending |

**Test totals:** API **447** pytest tests (cms: 69 test functions, parametrized; Ruff, mypy, `makemigrations --check`
clean, OpenAPI validates with `--fail-on-warn`); web **170** Vitest; Playwright **123 passed** on the CI stack
(`just verify`, 37 skipped by design: admin/content-changing flows run once on desktop Chromium).

## Constitution re-check (after implementation)
- **I (API-first):** CMS content only through `/api/v1/cms/*`; block shapes generated from the Wagtail block
  definitions into OpenAPI (`PageBodyBlock` union in `@moc/api-client`); slug guard, fallback and announcement
  selection live in the backend.
- **II (spec-driven):** spec → plan → tasks → implement (5 stories, one commit each) → converge (Phase 9, 1 task).
- **III (tests first):** policy, permissions, moderation, resolve/fallback, preview expiry, sanitising,
  revalidation and seed all have pytest; every story has E2E.
- **IV (bilingual, structured):** wagtail-localize en → hi; only library blocks (no raw HTML, rich text nh3-sanitised);
  one backend block = one React component; `check-i18n` identical keys.
- **V (premium, accessible, fast):** token-only block themes in the AA contrast test; server-only blocks with no
  client JS (research R16); budgets gated by CI (see SC-002).
- **VI (secure):** `/cms-admin/` behind the staff 2FA policy + `access_admin`; Wagtail user/group editing disabled;
  every page/snippet action in Wagtail's log; `/cms-revalidate` secret-checked (constant time) and 404 at the router;
  original images 404 at the router; prod guard requires `CMS_REVALIDATE_SECRET`.
- **VII (self-hosted):** no new services; WhiteNoise serves admin assets from the api container (R15).
- **VIII (simplicity):** Wagtail built-ins (settings, snippets, workflow, logs), wagtail-localize,
  wagtail-headless-preview; one cache tag.
- **IX (automation):** `just seed-cms`, `just cms-revalidate`, block → JSON Schema generator, updated `new-cms-block` skill.

**PASS**, with SC-007's timed manual walk-through pending.

## Quickstart results
| Story | Check | Result |
|---|---|---|
| US1 | `/` and `/hi` show the seeded composition (hero, stats, why-us, institute CTA, FAQ) | ✅ dev stack + E2E |
| US2 | edit hero → Publish → visible ≤ 10 s; history lists the editor; Editor only submits; no 2FA → code step; `/cms-admin/users/` 404 | ✅ E2E + pytest |
| US3 | preview of unsaved draft; expired link → "This preview has expired" | ✅ E2E + pytest |
| US4 | `/dev/blocks` (en/hi, light/dark), keyboard use of FAQ, carousel, video, lightbox; reduced motion | ✅ E2E |
| US5 | Standard page + Hindi fallback notice; localize translation; nav change; site-wide announcement + dismissal; slug `courses` refused; legal pages from the CMS | ✅ E2E + pytest |

## Known issues and decisions
- **Client components inside blocks are not allowed (R16).** Next bundles every client component of the CMS route
  into its entry chunk (even via `dynamic()`); the first library version with two islands pushed the home to
  155,816 B. The lightbox now uses native popovers (no arrow keys: Previous/Next buttons) and the video facade a
  tiny inline script (after client-side navigation it falls back to the YouTube link).
- **Announcement timing:** start/end are honoured within the 5-minute cache safety net (R7).
- **Unknown paths:** `dynamicParams` lets any path render once and cache its 404 for 5 minutes (acceptable at this
  scale; revisit with a path allow-list if crawlers make the cache grow).
- **Consent version vs Legal page version:** the sign-up consent still records `LEGAL_*_VERSION`; the Legal page's
  version field reminds editors to keep both in sync (spec Assumptions).
- **Local Lighthouse is advisory** (Windows chunking); CI is the gate.
- The two static legal routes were deleted in the US3 commit although they belong to US5 (history note only).

## CI
Final run 41572454933: all 6 jobs green in **13 min 23 s** (slice 001: 9 min 28 s). The Lighthouse legs now start a
seeded API before building the web (research R9). Over the 10-minute goal: trim in slice 014 (cache `uv sync`, or
run one Lighthouse leg on PRs and both on `main`).
