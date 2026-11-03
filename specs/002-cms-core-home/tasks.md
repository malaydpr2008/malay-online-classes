---
description: "Task list for Slice 002 · CMS Core + Home"
---

# Tasks: CMS Core + Home (Slice 002)

**Input**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: **included**, written first for domain rules (constitution III): admin policy, permissions/moderation, resolve/fallback, preview expiry, sanitising, slug guard, revalidation. Every story has an acceptance test.

## Format: `[ID] [P?] [Story] Description`
[P] = parallelisable (different files, no unfinished dependency). [USn] = user story from spec.md.

---

## Phase 1: Setup

- [x] T001 Add the API dependencies in `apps/api/pyproject.toml`: `wagtail~=8.1`, `wagtail-localize~=1.14`, `wagtail-headless-preview~=0.9`, `nh3`. Then `uv lock` and `uv sync`
- [x] T002 Create the `cms` app skeleton (`apps/api/cms/{__init__,apps}.py`, `blocks/`, `tests/`, `management/commands/`). Add to `config/settings/base.py`:
  - **Apps:** Wagtail apps (core, admin, users, images, documents, snippets, search, sites, embeds off, contrib.settings), `modelcluster`, `taggit`, `wagtail_localize`, `wagtail_localize.locales`, `wagtail_headless_preview`, `cms`.
  - **Wagtail settings:** `WAGTAIL_SITE_NAME`, `WAGTAILADMIN_BASE_URL`, `WAGTAIL_I18N_ENABLED`, `WAGTAIL_CONTENT_LANGUAGES`, `WAGTAILIMAGES_EXTENSIONS`/`MAX_UPLOAD_SIZE`, `WAGTAIL_HEADLESS_PREVIEW`, `WAGTAILADMIN_RICH_TEXT_EDITORS` feature list (R14).
  - **Revalidation:** `CMS_REVALIDATE_SECRET`, `WEB_REVALIDATE_URL`.
- [x] T003 [P] Mount `/cms-admin/` (wagtailadmin urls) and `/api/v1/cms/` in `apps/api/config/urls.py`. Route `/cms-admin/*` to the api in `infra/docker/caddy/Caddyfile.dev`; answer 404 for `/cms-revalidate*` and `/media/original_images/*`
- [x] T004 [P] Add `CMS_REVALIDATE_SECRET`, `WEB_REVALIDATE_URL` and `NEXT_PUBLIC_DEV_ROUTES` to `.env.example`, `.env`, `compose.dev.yml` (api + web) and `compose.ci.yml`:
  - **CI api:** the command runs `migrate && seed_cms && gunicorn`.
  - **CI web:** `depends_on` a healthy api; the healthcheck uses `/auth/login`.
  - **CI web build arg:** `NEXT_PUBLIC_DEV_ROUTES=true`.

  Extend the prod guard (`config/settings/guards.py`): a non-empty `CMS_REVALIDATE_SECRET` is required, with a test in `core/tests/test_prod_checks.py`
- [x] T005 [P] Add `just` recipes: `seed-cms`, `cms-revalidate`. `e2e` and `lighthouse` pass `API_INTERNAL_URL=http://127.0.0.1:8080`

## Phase 2: Foundational (blocks every story)

- [x] T006 Shared blocks in `apps/api/cms/blocks/common.py`: `CommonOptionsBlock`, `LinkBlock` (exactly one of page/url, representation `{label, href, external}`), `ImageBlock` (alt required unless decorative; renditions → `{src, width, height, alt, sources}`), `CtaBlock`. Tests first in `cms/tests/test_blocks_common.py`
- [x] T007 `apps/api/cms/paths.py`: `canonical_path(page)`, `find_live_page(path)`, `RESERVED_SLUGS`, `localized(page, locale)`. `apps/api/cms/richtext.py`: page-link handler + per-locale link rewrite + nh3 sanitise. Tests first in `cms/tests/test_richtext.py` (scripts, styles and `on*` attributes stripped; internal links get the `/hi` prefix; external links get `rel=noopener`)
- [x] T008 Models in `apps/api/cms/models.py` per [data-model.md](data-model.md): `BasePage`, `HomePage`, `StandardPage`, `LegalPage`, the snippets `Testimonial`, `NavigationMenu`, `Footer`, `Announcement`, and `SiteSettings`. Use `PageBodyBlock` with the blocks registered so far (it grows story by story). Add the slug guard (`clean()` refuses reserved top-level slugs). Then `makemigrations cms`. Tests in `cms/tests/test_models.py` (slug guard, one home per locale, announcement window)
- [x] T009 Data migration `cms/migrations/0002_locales_permissions_workflow.py` per [contracts/permissions.md](contracts/permissions.md):
  - create the `hi` locale;
  - grant group permissions;
  - remove Wagtail's default groups;
  - point the workflow task at Reviewer + Admin.

  Tests first in `cms/tests/test_permissions.py` (each role's page/snippet/settings rights; Editor can't publish; Reviewer can).
- [x] T010 Admin policy: `apps/api/cms/admin_policy.py` middleware (R10), registered in `MIDDLEWARE` after `AccountMiddleware`. `cms/wagtail_hooks.py`: hide the Users/Groups menu items and register the snippet viewsets. Tests first in `cms/tests/test_admin_policy.py`:
  - anonymous / non-staff / no TOTP / no MFA this session / no `access_admin` / allowed;
  - covers the dashboard, page edit, a chooser, preview, login, the image add view, settings, and the 404 for users/groups.
- [x] T011 Block → JSON Schema generator `apps/api/cms/schema.py` (R3) plus a spectacular `POSTPROCESSING_HOOKS` entry. Tests in `cms/tests/test_schema.py`: Struct/List/Stream/Choice mapping, required fields, the discriminator, nested Columns
- [x] T012 API: `cms/serializers.py`, `cms/views.py`, `cms/urls.py` for `pages/resolve`, `pages/paths` and `site` ([contracts/cms-api.md](contracts/cms-api.md)), with `translation.override(locale)`. Tests first in `cms/tests/test_resolve.py` (path normalisation, en/hi, fallback flag, 404, unpublished hidden, translations list) and `cms/tests/test_site_api.py` (nav fallback en, footer, announcement window/newest, settings)
- [x] T013 Revalidation: `cms/revalidate.py` (`schedule()`: on_commit + coalescing), `cms/tasks.py` (`revalidate_web`, retries), `cms/signals.py` (triggers from [contracts/revalidation.md](contracts/revalidation.md)), and the `cms_revalidate` command. Tests first in `cms/tests/test_revalidate.py`, using `responses`: publish → one POST with the secret; a burst is coalesced; no secret → no call; 5xx → retry
- [x] T014 `just gen-client`. Then write the web CMS lib `apps/web/src/lib/cms.ts`:
  - `getPage`, `getPaths`, `getSiteChrome`, `getPreview`;
  - tag `cms` and `revalidate: 300`, `AbortSignal.timeout(3000)`;
  - soft failure at build time, throw at runtime (R8).

  Vitest `tests/unit/cms-lib.test.ts`.
- [x] T015 Web block runtime:
  - `src/blocks/registry.ts` (typed map `type → component`), `src/blocks/BlockStream.tsx` (skip unknown + warn once), `src/blocks/BlockFrame.tsx` (theme scope, spacing, width, anchor, visible_on);
  - `src/components/cms/{Picture,RichText,CmsLink}.tsx`;
  - block theme scopes in `src/styles/tokens.css` and their pairs in `tests/unit/tokens-contrast.test.ts`.

  Vitest `tests/unit/blocks-runtime.test.tsx`.
- [x] T016 Web routes: `app/[locale]/[[...slug]]/page.tsx` (CMS page → upcoming → 404; metadata, fallback notice) replaces `app/[locale]/page.tsx` and `app/[locale]/[...slug]/page.tsx`. `app/cms-revalidate/route.ts` (secret check, `revalidateTag("cms", { expire: 0 })`), with the proxy matcher excluding it. Vitest `tests/unit/revalidate-route.test.ts`

**Checkpoint**: the API resolves pages, the web renders a body with the registry, and publishing triggers revalidation.

## Phase 3: User Story 1 — CMS home in en/hi (P1) 🎯 MVP

- [x] T017 [P] [US1] Blocks `hero`, `rich_text`, `heading`, `feature_grid`, `stats`, `cta_banner`, `faq` (backend modules + `PageBodyBlock` registration + JSON-shape tests in `cms/tests/test_blocks.py`), following `/new-cms-block`
- [x] T018 [P] [US1] Web components `Hero`, `RichText`, `HeadingIntro`, `FeatureGrid`, `StatsCounter`, `CtaBanner`, `Accordion` (FAQ JSON-LD) in `apps/web/src/blocks/`, registered, with i18n `blocks.*` keys (en/hi). Vitest `tests/unit/blocks-home.test.tsx` (variants, roles, JSON-LD, reduced motion)
- [x] T019 [US1] Seed `cms/management/commands/seed_cms.py` + `cms/seed_content.py`:
  - replace Wagtail's welcome page with the HomePage (en) as the Site root; create the Hindi translation with Hindi text;
  - the home composition (hero, stats, feature grid, CTA, FAQ);
  - idempotent (re-running changes nothing; `--force` resets the home body).

  Test in `cms/tests/test_seed.py`.
- [x] T020 [US1] CI Lighthouse job (R9) in `.github/workflows/ci.yml`: services, uv, migrate, seed, gunicorn, build with `API_INTERNAL_URL`
- [x] T021 [US1] E2E `apps/web/e2e/cms-home.spec.ts`:
  - `/` and `/hi` show the seeded blocks in order (data attributes), `lang`, the Hindi font family and FAQ JSON-LD;
  - the existing `shell.spec.ts` home assertions are updated to the CMS home.

**Checkpoint**: seeded home renders from the CMS in both languages within budgets.

## Phase 4: User Story 2 — Edit and publish ≤ 10 s (P1)

- [x] T022 [US2] Admin experience in `cms/wagtail_hooks.py` and the panels in `models.py`:
  - the dashboard lists the home pages;
  - the Legal page help text;
  - block options collapsed;
  - the image alt error message;
  - log entries visible to Admins (Wagtail reports).

  Test in `cms/tests/test_admin_views.py`: an Admin with MFA can open the edit view of home; a publish writes a `PageLogEntry`.
- [x] T023 [US2] Moderation test in `cms/tests/test_moderation.py`: an Editor submits → the live revision is unchanged → a Reviewer approves → live → revalidation scheduled
- [x] T024 [US2] E2E `apps/web/e2e/cms-publish.spec.ts`:
  - an Admin with TOTP edits the home hero title in `/cms-admin/`, publishes, and `/` shows it within 10 s (measured);
  - the Hindi page is unchanged;
  - the original title is restored at the end;
  - an Editor sees no "Publish" action.

**Checkpoint**: acceptance "admin edits home and publishes, site updates within 10 s" proven.

## Phase 5: User Story 3 — Preview (P2)

- [x] T025 [US3] `BasePage.get_preview_url` override (locale-prefixed `/cms-preview`), the `preview` API view (token `max_age=3600`, no-store) + URL. Tests first in `cms/tests/test_preview.py` (valid draft, expired, forged, wrong content type, Hindi draft)
- [x] T026 [US3] `app/[locale]/cms-preview/page.tsx` (force-dynamic, noindex, "preview expired" state, `cms.preview*` i18n) + E2E `e2e/cms-preview.spec.ts` (draft visible via the admin preview URL, public page unchanged)

## Phase 6: User Story 4 — Full block library + gallery (P2)

- [x] T027 [P] [US4] Backend blocks `testimonials` (snippet resolve per locale), `timeline`, `image_text`, `gallery`, `video` (YouTube URL validation → id), `quote`, `callout`, `announcement`, `divider`, `columns` (nested stream), registered. Extend `test_blocks.py` with the shapes
- [x] T028 [P] [US4] Web components `Testimonials`, `Timeline`, `ImageTextSplit`, `Gallery` (+ island `islands/GalleryLightbox.tsx`), `VideoEmbed` (+ island `islands/VideoFacade.tsx`), `Quote`, `Callout`, `AnnouncementBar` (inline dismiss script), `Divider`, `Columns`, with i18n keys. Vitest `tests/unit/blocks-library.test.tsx`
- [x] T029 [US4] Gallery `app/[locale]/dev/blocks/page.tsx` + `src/blocks/fixtures.ts` (every block × variant × theme, sample text per locale), gated by `NEXT_PUBLIC_DEV_ROUTES`. Vitest: every registry type has fixtures for all its variants
- [x] T030 [US4] E2E `e2e/cms-blocks.spec.ts`: axe on `/dev/blocks` (light/dark, en/hi); keyboard use of the accordion, lightbox (open, arrows, Esc, focus return), video facade, and carousel region; reduced motion

## Phase 7: User Story 5 — Standard/legal pages, chrome, translations (P2)

- [x] T031 [US5] Shell chrome from the CMS:
  - `LocaleDocument` fetches `getSiteChrome`; `SiteShell` → `Header`/`NavLinks`/`MobileTabBar`/`MenuSheet` take `navItems`; `Footer` renders the CMS footer columns, contact and social links (fallbacks kept);
  - the site-wide `AnnouncementBar` above the header.

  Update `tests/unit/shell.test.tsx`.
- [x] T032 [US5] Seed the Legal pages (`/legal` container + `privacy`, `terms` with the current en/hi text and version), the navigation (en/hi), the footer (en/hi) and the settings defaults. Remove `app/[locale]/legal/{privacy,terms}/page.tsx` and the now-unused `legal.privacy/terms` message keys (keep `legal.draftNotice` and `version` if they are reused by the Legal template). Legal page template: version + last updated
- [x] T033 [US5] Translation admin flow: wagtail-localize "Translate" for pages and snippets (localize settings and permissions for Editors). Test in `cms/tests/test_translation.py`: a translated page via `TranslationCreator` resolves in hi; the snippet is localized in the site API
- [x] T034 [US5] E2E `e2e/cms-pages.spec.ts`:
  - Hindi fallback notice + `lang="en"` on a page without a translation;
  - a 404 for an unknown path;
  - the "coming soon" pages still work;
  - legal pages render with their version;
  - an Admin edits the nav label → visible ≤ 10 s;
  - an announcement shows site-wide and stays dismissed (no CLS).

## Phase 8: Polish & cross-cutting

- [x] T035 [P] Update `.claude/skills/new-cms-block/SKILL.md` with the real paths (`PageBodyBlock` in `cms/blocks/__init__.py`, fixtures file, test files) and `CLAUDE.md` (CMS conventions: `lib/cms.ts`, `cms` tag, islands rule, `/cms-admin`, seed/revalidate commands)
- [x] T036 [P] Docs: `docs/06-cms-blocks.md` (v1 status, deferred variants), `docs/03-domain-model.md` (CMS models as built), `docs/04-roles-permissions.md` (CMS permissions), ADR `docs/adr/0007-cms-delivery-and-revalidation.md` (own API + generated block schema + single-tag revalidation)
- [ ] T037 Run [quickstart.md](quickstart.md); `/ui-review /` and `/dev/blocks`; record `specs/002-cms-core-home/validation.md` (SC-001…SC-007, budgets from CI); set slice 002 ✅ in `docs/08-slice-roadmap.md`

---

## Dependencies & order
- **Setup → Foundational (T006–T016) → US1** (MVP). US2 needs US1 (seeded home). US3 needs Foundational (pages) only. US4 needs Foundational. US5 needs US1 (seed) and US4's `AnnouncementBar` (T028) for the site-wide bar.
- **Parallel:** T017 ∥ T018 (backend/web of the same blocks, against the contract); T027 ∥ T028.
- **Budget gate:** the CI Lighthouse job (T020) must pass before the shell changes (T031) land; re-check after T031.

## Notes
- Deferred by design: Hero `video-bg` and uploaded-video embeds (slice 004), blocks 6–9, 24–28, 30, 31 (their slices).
- Seeded content is honest (no fabricated testimonials or numeric claims).

## Phase 9: Convergence

- [x] T038 Point the compose.ci.yml web healthcheck at a static route (`/auth/login`) so a health probe never renders (and caches) a CMS page before the API is seeded, per T004 / plan risk "404 cached while the API is still seeding" (partial)

## Phase 10: Convergence

- [ ] T039 Get both CI Lighthouse legs (`/`, `/hi`) and the E2E job green on the island-free build (popover lightbox, inline-script video) and record the measured JS, scores and LCP in `validation.md`, per SC-002 / FR-027 (partial)
- [x] T040 Update `contracts/blocks.md` rows 13–14 to the popover lightbox and inline-script video facade (no client JavaScript), per plan R16 / FR-027 (contradicts)
