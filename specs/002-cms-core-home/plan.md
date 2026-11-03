# Implementation Plan: CMS Core + Home (Slice 002)

**Branch**: `002-cms-core-home` | **Date**: 2026-11-03 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/002-cms-core-home/spec.md`

## Summary

Wagtail 8.1 arrives as a **headless** CMS in a new `cms` Django app:
- **Content model:** Home, Standard and Legal pages with a `body` StreamField built from the v1 block library (17 blocks), translatable snippets (Testimonial, NavigationMenu, Footer, Announcement), and generic `SiteSettings`.
- **Admin:** `/cms-admin/`, behind the slice-001 staff 2FA policy. Roles map to Wagtail page, collection and snippet permissions, and a moderation workflow applies to Content Editors. Wagtail's own user and group editing is disabled.
- **API:** our own DRF endpoints under `/api/v1/cms/` (resolve page by path + locale, page paths, site chrome, preview). Each block's JSON Schema is **generated from the Wagtail block definitions** into the OpenAPI document, so the web app gets typed blocks from `@moc/api-client` (constitution I).
- **Web:** one ISR catch-all route renders CMS pages through a typed block registry of **server components**. Only the video and lightbox islands ship browser code, and only on pages that use them. On publish, a Celery task calls an internal, secret-protected Next route handler that expires the `cms` cache tag, so the next request is fresh (≤ 10 s). Previews render on an uncached `/cms-preview` route from wagtail-headless-preview tokens.
- **Translation:** wagtail-localize (en → hi, synced structure). Paths mirror English slugs, and a missing Hindi page falls back to English with a notice.
- **Home:** a seed command creates the home composition (en + hi), legal pages, navigation, footer and settings.
- **CI:** Lighthouse now measures the real CMS home (an API with seeded content runs inside the Lighthouse job).

Decisions: [research.md](research.md) R1–R14.

## Technical Context

**Language/Version**: unchanged (Python 3.13 / Django 5.2; TypeScript 5 / Next.js 16.4).

**Primary Dependencies (new)**:
- **API:** `wagtail` ~8.1 (with `wagtail.contrib.settings`, `wagtail.snippets`, `wagtail.images`, `wagtail.documents`), `wagtail-localize` ~1.14, `wagtail-headless-preview` ~0.9, `nh3` (rich-text sanitiser).
- **Web:** none. Native `<details>`, `<dialog>`, CSS scroll-snap and `@property` animations instead of libraries.

**Storage**:
- **New tables:** Wagtail core, images, documents, search, localize, headless-preview, plus `cms_*` (pages, snippets, settings).
- **Media:** renditions are written to the existing `media` volume. Caddy serves `/media/images/` (renditions) and refuses `/media/original_images/` (FR-010).

**Testing**:
- **pytest** (`apps/api/cms/tests/`):
  - one JSON-shape test per block, and the schema generator;
  - page resolve by path/locale with fallback, and preview token expiry;
  - the admin policy on every `/cms-admin/` entry point;
  - role permissions (Editor can't publish), slug guard, rich-text sanitising;
  - revalidation signal → task → HTTP call (mocked with `responses`), and the seed's idempotency.
- **Vitest:** registry and each block (variants, roles), the announcement script, the `cms` lib fallbacks, and theme contrast pairs.
- **Playwright** (CI stack):
  - CMS home en/hi (blocks, `lang`, FAQ JSON-LD);
  - admin edit → publish → visible ≤ 10 s; editor submit-for-review;
  - preview, standard page + Hindi fallback, nav/footer/announcement;
  - `/dev/blocks` axe across themes, and keyboard checks of the interactive blocks.
- **Lighthouse:** both gates against the seeded CMS home.

**Target Platform / Project Type**: unchanged (monorepo web app + API).

**Performance Goals**:
- **Home budgets:** JS ≤ 153,600 B (CI), CLS ≤ 0.1, LCP ≤ 2.0 s (real throttling); Lighthouse ≥ 90 for performance, a11y and best practices.
- **Freshness:** publish → visible ≤ 10 s.
- **Preview:** ≤ 3 s.
- **API:** resolve p95 < 150 ms warm on the dev host.

**Constraints**:
- **Shell JS:** the home JS headroom is ~37 B, so shell client code may not grow (nav items move from messages to props; net ≤ 0).
- **Static builds:** builds must succeed without an API (Docker image build and the CI `web` job), so CMS fetches fail soft at build time.
- **No browser preview secret:** preview tokens travel only in the URL and are validated server-side.

**Scale/Scope**:
- **Data:** 3 page types, 4 snippets, 1 settings model, 17 blocks (+ 4 shared sub-blocks).
- **API:** 4 public endpoints and 1 internal web route handler.
- **Web:** ~22 new components and ~40 i18n keys per language.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| # | Principle | How this slice complies | Status |
|---|---|---|---|
| I | API-first, one backend | The web app reads CMS content only via `/api/v1/cms/*` in the OpenAPI schema; block shapes are generated into the schema, so the web app and the future RN app share typed blocks. The slug guard, fallback and announcement selection are backend rules | ✅ |
| II | Vertical slices | Spec → plan → tasks; US1–US5 each demoable (seed → home; admin publish; preview; gallery; pages/chrome) | ✅ |
| III | Test-first | pytest first for the admin policy, permissions/moderation, resolve/fallback, preview expiry, sanitising, slug guard, revalidation; one acceptance test (pytest or E2E) per story | ✅ |
| IV | Bilingual, structured | wagtail-localize en/hi for pages and snippets; only StreamField blocks, no raw HTML (rich text sanitised by nh3); one backend block = one React component; new UI strings in both languages | ✅ |
| V | Premium, accessible, fast | Server-rendered blocks, token-only themes (contrast tested), AVIF/WebP renditions with dimensions, lazy islands, Lighthouse gates on the real CMS home | ✅ |
| VI | Secure & private | `/cms-admin/` behind the staff 2FA policy + CMS permission; Wagtail user/group editing disabled (role rules stay in `/admin/`); Wagtail logs every page/snippet action; revalidation route is secret-protected and blocked at the router; original images not served | ✅ |
| VII | Self-hosted ops | No new services. Wagtail runs in the existing api container; renditions live in the existing media volume | ✅ |
| VIII | Simplicity | Wagtail built-ins (settings, snippets, workflows, logs), wagtail-localize and wagtail-headless-preview instead of custom code; one cache tag (`cms`) instead of a dependency graph; no client libraries for carousel/accordion/lightbox | ✅ |
| IX | Automate repetition | Block → JSON Schema generator (no hand-written block types); `just seed-cms`, `just cms-revalidate`; `new-cms-block` skill updated with the concrete paths | ✅ |

**Gate result:** PASS. Re-check after design: PASS. See Complexity Tracking for the two justified items.

## Project Structure

### Documentation (this feature)

```text
specs/002-cms-core-home/
├── plan.md · research.md · data-model.md · quickstart.md · tasks.md
├── contracts/
│   ├── cms-api.md          # /api/v1/cms/* endpoints, shapes, caching, errors
│   ├── blocks.md           # block catalogue v1: fields, variants, JSON value per block
│   ├── revalidation.md     # CMS → web update signal (internal route, secret, coalescing)
│   ├── web-routes.md       # catch-all, /cms-preview, /dev/blocks, /cms-revalidate, legal moves
│   ├── permissions.md      # roles → Wagtail permissions, workflow, admin policy
│   └── env.md              # new .env keys
└── checklists/requirements.md
```

### Source Code (changes)

```text
apps/api/
├── cms/                                  # new app
│   ├── models.py                         # BasePage, HomePage, StandardPage, LegalPage; snippets; SiteSettings
│   ├── blocks/{__init__,common,hero,rich_text,heading,feature_grid,stats,testimonials,timeline,
│   │          image_text,gallery,video,quote,callout,accordion,cta,announcement,divider,columns}.py
│   ├── schema.py                         # Wagtail block → JSON Schema; spectacular postprocessing hook
│   ├── richtext.py                       # expand links per locale + nh3 sanitise
│   ├── paths.py                          # canonical path ⇄ page (en tree), RESERVED_SLUGS
│   ├── serializers.py · views.py · urls.py   # /api/v1/cms/{pages/resolve,pages/paths,site,preview}
│   ├── revalidate.py · tasks.py · signals.py  # publish/snippet/settings → coalesced Celery task → web
│   ├── admin_policy.py                   # CmsAdminPolicyMiddleware (/cms-admin/)
│   ├── wagtail_hooks.py                  # snippets viewsets, hide users/groups, slug guard
│   ├── management/commands/{seed_cms,cms_revalidate}.py · seed_content.py
│   ├── migrations/0001_initial · 0002_locales_permissions_workflow (data)
│   └── tests/
├── config/settings/base.py               # Wagtail, localize, images, preview, revalidation settings
├── config/urls.py                        # /cms-admin/, /api/v1/cms/
└── core/schema.py                        # (hook registered in SPECTACULAR_SETTINGS)
apps/web/src/
├── app/[locale]/[[...slug]]/page.tsx      # CMS pages + "coming soon" + 404 (replaces page.tsx and [...slug])
├── app/[locale]/cms-preview/page.tsx      # uncached preview
├── app/[locale]/dev/blocks/page.tsx       # gallery (404 unless NEXT_PUBLIC_DEV_ROUTES=true)
├── app/cms-revalidate/route.ts            # internal webhook → revalidateTag("cms", { expire: 0 })
├── blocks/{registry.ts,BlockStream.tsx,BlockFrame.tsx,<Block>.tsx…,islands/*}
├── blocks/fixtures.ts                     # gallery sample data (variants × themes)
├── lib/cms.ts                             # typed fetchers (tags, timeouts, build-time soft fail)
├── components/cms/{CmsPage,Picture,RichText,CmsLink,FallbackNotice}.tsx
├── components/shell/{SiteShell,Header,Footer,NavLinks,MobileTabBar,MenuSheet,LocaleDocument}.tsx  # chrome via props
├── styles/tokens.css                      # block theme scopes
└── messages/{en,hi}.json                  # blocks.*, cms.*
infra/docker/                              # Caddy: /cms-admin/*, block /cms-revalidate + originals; CI seed; env
.github/workflows/ci.yml                   # Lighthouse job runs an API with seeded CMS
```

**Structure decision**: one new Django app, `cms`, owns pages, blocks, snippets, settings and the headless API. Blocks are one module each (they grow independently, and the `new-cms-block` skill scaffolds one file). The web block registry lives in `src/blocks/`, as `docs/06-cms-blocks.md` already prescribes.

## Interfaces at a glance

- `GET /api/v1/cms/pages/resolve/?path=/about&locale=hi` → `CmsPage` (200), 404. Includes `fallback: true` when the Hindi translation is missing.
- `GET /api/v1/cms/pages/paths/` → `[{path, page_type, locales, last_published_at}]` (generateStaticParams, sitemap in 008).
- `GET /api/v1/cms/site/?locale=hi` → `{settings, navigation, footer, announcement}`.
- `GET /api/v1/cms/preview/?content_type=cms.homepage&token=…` → `CmsPage` (no-store), 404 `preview_expired`.
- Web internal: `POST /cms-revalidate` with `X-Revalidate-Secret` → `{revalidated: true}` (contracts/revalidation.md).

## Tests that prove each acceptance criterion

| Criterion | Test |
|---|---|
| Admin edits home, publishes, site updates ≤ 10 s (SC-001) | `e2e/cms-publish.spec.ts` (Wagtail UI edit → publish → poll `/` with a 10 s deadline); pytest `test_revalidate.py` (signal → task → POST) |
| Lighthouse mobile ≥ 90, budgets (SC-002) | CI `lighthouse` job (simulated + real-throttling LCP) on the seeded CMS home, `/` and `/hi` |
| Hindi renders correctly (SC-003) | `e2e/cms-home.spec.ts` (`lang="hi"`, Hindi block text, Devanagari font family applied); `/ui-review` visual check |
| Blocks/gallery a11y (SC-004) | `e2e/cms-blocks.spec.ts` (axe on `/dev/blocks` light/dark en/hi, keyboard on accordion/lightbox/video/carousel); Vitest per block; token contrast test incl. block themes |
| Admin policy + moderation (SC-005) | pytest `test_admin_policy.py` (every `/cms-admin/` URL family), `test_permissions.py` (Editor can't publish, Reviewer can) |
| Preview (SC-006) | pytest `test_preview.py` (valid/expired/forged token, no-store); `e2e/cms-preview.spec.ts` |
| Standard pages, fallback, chrome (US5) | pytest `test_resolve.py`, `test_site_api.py`; `e2e/cms-pages.spec.ts` |

## Performance plan

- **Server-only blocks:** every block is a server component. Interactivity is native HTML: `<details>` (FAQ), CSS scroll-snap (testimonials), and CSS `@property` count-up (stats, disabled under reduced motion).
- **Islands (superseded by research R16: no client components in blocks; popover lightbox + inline video script):** the only islands were to be `VideoFacade` (click-to-load YouTube) and `GalleryLightbox` (`<dialog>`). They are imported only by their blocks, so their chunks load only on pages that render them. The home seed uses neither.
- **Announcement dismiss:** a ~300 B inline script placed right after the bar (no chunk, no layout shift: it hides before first paint).
- **Images:** `<picture>` with AVIF/WebP `srcset`, explicit width/height, `loading="lazy"` except in the hero (`fetchpriority="high"`). No `next/image` runtime.
- **Shell:** nav items come from CMS props instead of message lookups, so the client code doesn't grow. The footer stays a server component. The CI budget is the authority; if it is exceeded, recover bytes by moving the footer's `LocaleSwitchLink` usage to plain server links (R12).
- **ISR:** every CMS fetch carries the tag `cms` with a 300 s safety-net revalidate, so pages are static between publishes.

## Risks

| Risk | Mitigation |
|---|---|
| Home JS budget (37 B headroom) | No new shell client code, islands are route-local, CI gate; fallback savings listed (R12) |
| Builds without an API (Docker, CI web job) | Build-time fetches fail soft (empty static params, fallback chrome); CMS pages render on first request and are then cached. A runtime API error throws, so ISR keeps serving the stale page |
| A 404 cached while the API is still seeding | `web` waits for a healthy `api` in compose; the web healthcheck uses a static route; the CI api command seeds before serving |
| Wagtail default groups "Editors"/"Moderators" become staff via `holds_staff_role` | The data migration deletes them (when empty) and repoints the default workflow to Reviewer + Admin |
| Wagtail editor UI is brittle for E2E | The publish spec targets stable field names (`body-0-value-title`) and the footer "Publish" action; the restore step keeps other specs independent |
| wagtail-localize editing flow for synced translations | The seed creates Hindi pages via `copy_for_translation` (manually editable); the quickstart documents the "Translate" flow for new pages |

## Complexity Tracking

| Item | Why needed | Simpler alternative rejected because |
|---|---|---|
| Block → JSON Schema generator (`cms/schema.py`) | Typed blocks in the generated client for web and RN (constitution I, IX) from one source of truth | Hand-written serializers or TS types for 17 blocks drift on every block change |
| Own headless endpoints instead of Wagtail API v2 | Fits drf-spectacular/OpenAPI and our auth defaults; needs path + locale resolution with fallback | Wagtail API v2 is dynamically typed (no stable OpenAPI) and has no locale-fallback rule |
