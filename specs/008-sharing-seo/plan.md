# Implementation Plan: Sharing & SEO (Slice 008)

**Branch**: `008-sharing-seo` | **Date**: 2026-11-09 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/008-sharing-seo/spec.md`

## Summary

Every public page gets a complete head (canonical, hreflang only where both languages exist, Open Graph and Twitter tags, a 1200×630 preview image) and JSON-LD (Organization and WebSite on home, Course, VideoObject, FAQPage, BreadcrumbList). Preview cards are rendered by the API with Pillow + Raqm, because `next/og` cannot shape Devanagari (R1, spike). Course, masterclass, lesson, path and Question pages get a Share button: server-rendered WhatsApp and Facebook links with UTM, plus a small route-local island for native sharing, copy, "start at" and anonymous `ShareEvent` recording. Admins see a Shares report in the CMS admin. The site serves a real `robots.txt` and sitemaps from API-owned entries, behind an indexing switch that is off by default. Lighthouse SEO becomes a hard CI gate. External checks (Facebook, WhatsApp, Rich Results) run at wrap-up through a temporary tunnel.

## Technical Context

**Language/Version**: Python 3.13, TypeScript strict

**Primary Dependencies**: Django 5.2, DRF, drf-spectacular, Wagtail 8.1, Pillow 13 (existing) with system `libraqm0` (new apt package in the API image); Next.js 16, next-intl. Fonts: Inter and Noto Sans Devanagari static TTFs (OFL), committed under `apps/api/sharing/fonts/`. No new Python or npm packages. `cloudflare/cloudflared` image (pinned) only for the wrap-up tunnel.

**Storage**: PostgreSQL (hub DB): one table `sharing_shareevent`. Media volume: `og/` card cache. Redis DB 3: throttle `share`.

**Testing**: pytest, Vitest, Playwright + axe, Lighthouse CI (SEO now `error`)

**Target Platform**: Docker on the Windows dev PC; home Ubuntu server later

**Project Type**: Web application (`apps/api`, `apps/web`, `packages/api-client`)

**Performance Goals**: card first render < 1 s, cached afterwards (SC-006); sitemap section query count bounded; share island ≤ 3 KB gzip on content routes only

**Constraints**: home JS ≤ 153,600 B (now ~153,563 B: no new code on home or in the shell); LCP ≤ 2.0 s; CLS ≤ 0.1; no client components in blocks or the shell; public pages ISR

**Scale/Scope**: 5 user stories, 28 FRs, 1 new app (`sharing`), 1 model, 4 endpoints + 1 image route, 1 admin report, 3 web routes, 1 server component + 1 client island, JSON-LD on 11 page types

## Constitution Check

*Gate: passed before Phase 0, re-checked after Phase 1 design.*

| Principle | How this slice complies | Status |
|---|---|---|
| I. API-first | Which image a page uses, card rendering, sitemap visibility and share validation are decided by the API ([contract](contracts/sharing-api.md)); the web only renders | ✅ |
| II. Vertical slices | Spec Kit flow; branch = spec folder; demoable on the seeded site | ✅ |
| III. Test-first | Card versioning, sitemap visibility, share validation/privacy and JSON-LD builders tested with the code; every story has API and E2E tests (below) | ✅ |
| IV. Bilingual, structured | Cards, share text, labels and JSON-LD in en and hi; Hindi shaping proven by test (R1); no raw HTML | ✅ |
| V. Premium, accessible, fast | Tokens; native popover (Esc, focus return); axe on the sheet; zero JS added to home, catalog, blocks and shell (R4); budgets below | ✅ |
| VI. Secure, private | ShareEvent holds no personal data; throttle; report only for Admin with 2FA; indexing off by default | ✅ |
| VII. Self-hosted | Cards rendered and cached on our server; no external image service; tunnel is temporary and wrap-up only | ✅ |
| VIII. Simplicity | One apt package instead of a browser; static files after first render; Wagtail `ReportView`; route handlers for XML | ✅ (one deviation, below) |
| IX. Automate | `/new-api-resource sharing ShareEvent`; `just share-tunnel`; `just og-check` (renders sample cards); Lighthouse SEO assertion | ✅ |

Post-design re-check: no new violations.

## Complexity Tracking

| Deviation | Why needed | Simpler alternative rejected because |
|---|---|---|
| Cards rendered with Pillow + Raqm in the API, not `next/og` as `docs/05` says | Satori draws Hindi wrongly (R1 spike) | `next/og` breaks FR-005 for every Hindi page |
| `ShareEvent` has no `created_by`/`updated_at` | anonymous, append-only rows (data-model) | the fields would always be empty or equal `created_at` |

## Project Structure

### Documentation

```text
specs/008-sharing-seo/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md
├── contracts/sharing-api.md · contracts/permissions.md
├── checklists/requirements.md
└── validation.md          (at wrap-up)
```

### Source Code

```text
apps/api/
├── sharing/                      # NEW
│   ├── models.py                 # ShareEvent
│   ├── cards.py                  # Card inputs, version hash, card_for(kind, page/snippet, locale) (R2, R3)
│   ├── render.py                 # Pillow + Raqm layout: brand frame, title (≤3 lines, ellipsis), badge, colour, picture, script runs (R1)
│   ├── fonts/                    # Inter-{Bold,Regular}.ttf, NotoSansDevanagari-{Bold,Regular}.ttf, OFL.txt
│   ├── og_views.py · og_urls.py  # /og/{kind}/{key}/{locale}-{version}.jpg
│   ├── sitemap.py                # sections and entries from the public selectors (R8)
│   ├── serializers.py · views.py · urls.py · throttles.py   # share-events, seo/sitemap
│   ├── wagtail_hooks.py · reports.py   # Shares report (R7)
│   ├── site_setup.py             # grant view_shareevent to Admin
│   └── tests/
├── courses/api.py · cms/api.py · qa/selectors.py   # seo.image → card (R3); lesson.published_at
├── Dockerfile                    # + libraqm0 in the base stage
└── config/urls.py · settings     # /og/ route, throttle rate, INSTALLED_APPS

apps/web/
├── src/app/robots.ts                         # R9 (replaces public/robots.txt)
├── src/app/sitemap.xml/route.ts              # index
├── src/app/sitemaps/[section]/route.ts       # sections ("{section}.xml")
├── src/lib/seo.ts                            # localeAlternates(path, locale, locales) (R10), pageMetadata() helper
├── src/lib/seo/jsonld.ts · JsonLd.tsx        # builders (R11)
├── src/lib/sharing/url.ts                    # shareUrl(), shareText() (R5)
├── src/components/sharing/ShareBar.tsx       # server markup (R4)
├── src/components/sharing/client/ShareEnhancer.tsx   # island
├── src/app/[locale]/{courses/[course],courses/[course]/[lesson],masterclass/[course],paths/[path],answers/[question]}/page.tsx   # ShareBar + metadata + JSON-LD
├── src/app/[locale]/{page,[[...slug]],courses,paths,answers,subjects/[subject]}/…   # metadata + JSON-LD
├── src/blocks/Accordion.tsx                  # skip FAQPage when the page already has one
├── next.config.ts                            # X-Robots-Tag when SEO_INDEXABLE is off; htmlLimitedBots if needed (R12)
├── lighthouserc.json                         # seo → error
├── messages/{en,hi}.json                     # Share namespace
└── tests/unit/{jsonld,share-url,seo-alternates,robots,sitemap-xml}.test.ts · e2e/{share,seo}.spec.ts

infra/docker/caddy/Caddyfile.dev (+ CI)       # /og/* → media file or api
infra/docker/compose.{dev,ci}.yml             # SEO_INDEXABLE (ci: true), tunnel service (profile "tunnel")
justfile                                      # share-tunnel, og-check
```

**Structure Decision**: one new backend app `sharing` holds both share tracking and the SEO data endpoints (cards and sitemap) because they share the content-resolution code; the web keeps share UI route-local (ESLint `no-restricted-imports` from `blocks/` and `components/shell/`, as in 005–007).

## Performance budgets

| Budget | How it holds |
|---|---|
| Home JS ≤ 150 KB | Home gets only metadata and JSON-LD (server HTML). `ShareBar` is not rendered on home or the catalog; ESLint and a Vitest import guard keep `components/sharing/client` out of `blocks/`, `components/shell/` and the CMS route. CI (or the backup gate) decides |
| Home/catalog LCP ≤ 2.0 s, CLS ≤ 0.1 | No visible change on those pages; JSON-LD adds < 2 KB HTML |
| Course, lesson, masterclass, path, Question | Share button is server HTML of fixed size (no CLS); the island hydrates after the page (≤ 3 KB gzip, measured in `validation.md`); `just lcp-compare` within 5 % (SC-005) |
| Cards | First render ≈ 100 ms in the API, then a static file via Caddy (SC-006); measured in `validation.md` |
| Sitemap | One query per section plus translations prefetch; query count asserted; fetched with the `cms` tag |

## en/hi strings

Namespace `Share` (server labels; the island receives its labels as props). Badges for cards live in the API (`sharing/render.py` uses Django translations, `locale/hi`).

| Key | English | Hindi |
|---|---|---|
| `share` | Share | शेयर करें |
| `sheetTitle` | Share this | इसे शेयर करें |
| `whatsapp` / `facebook` | WhatsApp / Facebook | WhatsApp / Facebook |
| `copy` | Copy link | लिंक कॉपी करें |
| `copied` | Link copied | लिंक कॉपी हो गया |
| `copyFailed` | Couldn't copy. Select the link below. | कॉपी नहीं हो सका। नीचे दिया लिंक चुनें। |
| `linkLabel` | Link to share | शेयर करने का लिंक |
| `startAt` | Start at {time} | {time} से शुरू करें |
| `close` | Close | बंद करें |
| `textCourse` | {title} — free course by Malay Online Classes {url} | {title} — Malay Online Classes का निःशुल्क कोर्स {url} |
| `textLesson` | {title} — free lesson by Malay Online Classes {url} | {title} — Malay Online Classes का निःशुल्क पाठ {url} |
| `textPath` | {title} — free learning path by Malay Online Classes {url} | {title} — Malay Online Classes का निःशुल्क लर्निंग पाथ {url} |
| `textQuestion` | {title} — free video answer by Malay Online Classes {url} | {title} — Malay Online Classes का निःशुल्क वीडियो उत्तर {url} |

Card badges (API, gettext): Course / कोर्स · Masterclass / मास्टरक्लास · Lesson / पाठ · Learning path / लर्निंग पाथ · Subject / विषय · Answer / उत्तर · Free / निःशुल्क. Site description fallback (`Metadata.siteDescription`): "Free courses and video answers in English and Hindi." / "अंग्रेज़ी और हिंदी में निःशुल्क कोर्स और वीडियो उत्तर।"

## API endpoints

See [contracts/sharing-api.md](contracts/sharing-api.md): `POST /api/v1/share-events/`, `GET /api/v1/seo/sitemap/`, `GET /api/v1/seo/sitemap/{section}/`, `GET /og/{kind}/{key}/{locale}-{version}.jpg`; changed `seo.image` and `lesson.published_at`. OpenAPI regenerated with `just gen-client`.

## Tests that prove each acceptance criterion

| Criterion | Tests |
|---|---|
| **Roadmap: previews validate in Facebook and WhatsApp** / US1, SC-001 | `sharing/tests/test_cards.py`: inputs per kind (cover/poster picture, colour, badge, fallback title); version changes with title, colour, cover, template; 1200×630 JPEG < 300 KB; long title ≤ 3 lines + ellipsis; Raqm available (`features.check("raqm")`) and a Hindi golden-image check of the conjunct test string (pixel diff tolerance); mixed-script runs. `test_og_view.py`: 200 + immutable cache, file written once, old version deleted, outdated version 301, non-public 404, unknown kind 404. `courses/tests`, `cms/tests`, `qa/tests`: `seo.image` is the card, CMS social image wins. `e2e/seo.spec.ts` (bot UAs): every page type in en and hi has absolute `og:image` that answers 200 `image/jpeg`, `og:title`, `og:description`, `og:url` = canonical, image dimensions, `twitter:card`, tags inside `<head>`. **Manual at wrap-up** (R14): Facebook Sharing Debugger and WhatsApp per page type, recorded in `validation.md` |
| **Roadmap: Rich Results test passes** / US3, SC-002 | `tests/unit/jsonld.test.ts`: Course (provider, offers, hasCourseInstance), VideoObject (thumbnailUrl, uploadDate, ISO duration, embedUrl, Clips), FAQPage, BreadcrumbList, Organization (from settings), WebSite; `<` escaped. `e2e/seo.spec.ts`: parses JSON-LD per page type; exactly one FAQPage on a course with FAQs and an FAQ block. **Manual at wrap-up**: Rich Results test by URL through the tunnel, zero errors |
| US2 share sheet / SC-004 | `tests/unit/share-url.test.ts`: UTM per channel, campaign, `t=`, Hindi path, text templates. `e2e/share.spec.ts` (desktop + mobile projects): links' `href`, copy + "Link copied" announcement, clipboard refused → URL field, native share stubbed (resolve → event; reject → no event), lesson "Start at" adds `t=` and the link seeks, Hindi labels, keyboard and Esc focus return, axe on the open sheet; Share absent on home, catalog and CMS pages |
| US3 robots, sitemap, canonical / SC-003, SC-007 | `sharing/tests/test_sitemap.py`: includes public items in every section; excludes draft, unpublished, non-public course, YouTube-hidden lesson, noindex CMS page, private routes; `hi` only for real translations; lastmod; unknown section 404; bounded queries. `tests/unit/robots.test.ts` (on/off), `sitemap-xml.test.ts` (index, alternates, escaping), `seo-alternates.test.ts` (both / English only / fallback). `e2e/seo.spec.ts`: robots content, every sitemap URL answers 200 with self-canonical and no noindex, `X-Robots-Tag` absent in CI. `lighthouserc.json` SEO `error ≥ 0.9` |
| US4 ShareEvent and report | `sharing/tests/test_share_events.py`: 204 for Visitor and Learner (CSRF), campaign derived, invalid kind/channel 400, non-public 404, throttle 429, stored fields contain no personal data (model field list asserted). `test_report.py`: Admin sees counts by channel and filters; Content Editor 403; staff 2FA policy. `e2e/share.spec.ts`: a WhatsApp click records one event |
| US5 attribution | `e2e/seo.spec.ts`: a URL with `utm_*` serves the same page with a clean canonical; a filtered catalog share keeps its filters and stays noindex |
| Budgets / SC-005 | Lighthouse CI (home JS, LCP, CLS, SEO); `tests/unit/import-guards.test.ts` gains `components/sharing/client`; `just lcp-compare` for course and lesson |

## Phases (for tasks)

1. **Setup**: `sharing` app skeleton, `libraqm0` in the Dockerfile, fonts, Caddy `/og/*`, `SEO_INDEXABLE`, message keys.
2. **US1 previews**: cards + view, `seo.image` everywhere, head metadata helper on all public routes, bot-UA E2E.
3. **US3 search engines**: robots, sitemap API + routes, alternates from `translations`, JSON-LD builders on all page types, Lighthouse SEO → error.
4. **US2 share sheet**: `ShareBar` + island on the five content routes.
5. **US4 tracking + report**: ShareEvent resource, recording from the island, Shares report.
6. **US5**: UTM/canonical checks.
7. **Polish**: `just share-tunnel`, `just og-check`, docs (`docs/05` image note, CLAUDE.md § Sharing), `lcp-compare`, `validation.md` at wrap-up.
