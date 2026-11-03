# Research: CMS Core + Home (Slice 002)

Each entry: decision · rationale · alternatives rejected.

## R1 · Wagtail 8.1 headless in a new `cms` app
- **Decision:** Wagtail 8.1 (Django 5.2 compatible, DRF ≥ 3.18), installed into the existing api container. The admin is at `/cms-admin/`, and Wagtail's `serve` is never used (no Wagtail URLs except the admin).
- **Why:** ADR-0001. Built-in page tree, revisions, workflows, logs, images and settings.
- **Rejected:** a separate CMS service (RAM, constitution VII); a custom Django admin (re-builds Wagtail).

## R2 · Own DRF endpoints, not Wagtail API v2
- **Decision:** `/api/v1/cms/pages/resolve/`, `/pages/paths/`, `/site/`, `/preview/`, as DRF views with drf-spectacular schemas.
- **Why:** constitution I needs a typed OpenAPI contract. Locale fallback and canonical paths are our rules (FR-023).
- **Rejected:** `wagtail.api.v2`. Dynamic fields give no stable schema, the router is a second API style, and there is no fallback rule.

## R3 · Block JSON Schema generated from block definitions
- **Decision:** `cms/schema.py` walks the StreamField definition and emits JSON Schema components into OpenAPI through a spectacular postprocessing hook:
  - StructBlock → object (required = `required=True` children);
  - ListBlock → array;
  - StreamBlock → array of `{type: const, id, value}` with a `type` discriminator;
  - ChoiceBlock → enum; Char/Text/URL/Email/RichText/Date → string; Integer → integer; Boolean → boolean.
  - Custom blocks with a custom `get_api_representation` declare `api_schema()`.

  Each block class becomes a named component (`HeroBlock`, `CommonOptions`, `Image`, `Link`…).
- **Why:** one source of truth. openapi-typescript turns it into a discriminated TS union for the registry.
- **Rejected:** a serializer per block (duplication); an untyped `body: any` (breaks I and the registry's type safety).

## R4 · Canonical paths mirror the English tree
- **Decision:** the single Wagtail `Site` root is the English HomePage. A page's public path is its English `url_path` relative to that root, without a trailing slash (`/about`). A Hindi page resolves through `translation_key` to its English source. `resolve(path, locale)` finds the live English page at that path, then its live translation; if there is none, it falls back to English with `fallback: true`.
- **Why:** FR-023 (paths identical in both languages). Translators never touch slugs.
- **Rejected:** per-locale slugs (dead `/hi/...` links when slugs differ); Wagtail i18n URL routing (we don't use Wagtail serving).

## R5 · Translation: wagtail-localize, manual translators
- **Decision:** `wagtail-localize` 1.14 with `WAGTAIL_CONTENT_LANGUAGES = en, hi`. Pages and snippets use `TranslatableMixin`. Settings (contact details, UPI, social links) are not translated. The seed creates Hindi pages with `copy_for_translation` and sets their Hindi text, so they are directly editable. New content uses localize's "Translate" (synced) flow.
- **Rejected:** wagtail-modeltranslation (field duplication, doesn't fit StreamFields well); machine translation (out of scope).

## R6 · Preview: wagtail-headless-preview + uncached `/cms-preview`
- **Decision:** pages use `HeadlessPreviewMixin`. Its `get_preview_url` is overridden to `/{hi/}cms-preview?content_type=…&token=…` (relative, same origin through Caddy, so it works in the admin's preview panel iframe). The API validates the signed token with `max_age=3600` and returns the page from `PagePreview`. Next renders it on a `dynamic = "force-dynamic"` route with `robots: noindex` and `Cache-Control: no-store`.
- **Why:** the token is the capability, so no draft-mode cookie (third-party-iframe cookie issues) and no cache bypass logic in the public route. This meets the "draft mode" goal (drafts bypass the cache) with less machinery.
- **Rejected:** Next `draftMode()` on the public catch-all (cookie inside the admin iframe, plus cache-bypass branching in every CMS route).

## R7 · Caching and revalidation: one `cms` tag, expire 0, 300 s safety net
- **Decision:** every CMS fetch uses `next: { tags: ["cms"], revalidate: 300 }`. On publish, unpublish, move, delete, snippet save or settings save, a signal schedules (after commit) a Celery task, coalesced with `cache.add("cms:revalidate", ttl=2 s)`. The task POSTs `WEB_REVALIDATE_URL` (`http://web:3000/cms-revalidate`) with `X-Revalidate-Secret`, retrying 3 times. The Next route handler calls `revalidateTag("cms", { expire: 0 })`, so the next request blocks for fresh data (no stale serve).
- **Why:** SC-001 (≤ 10 s). The site is small, so invalidating every CMS page costs a few re-renders, far simpler than dependency tracking (nav/footer/settings are on every page anyway). The 300 s window also bounds announcement start/end accuracy (5 min).
- **Rejected:** per-page tags (nav and footer still touch everything); `profile: "max"` (the first visitor after publish would still see stale content); time-based ISR only (minutes of delay).

## R8 · Builds without an API
- **Decision:** `lib/cms.ts` uses `AbortSignal.timeout(3000)`.
  - During `next build` (`NEXT_PHASE === "phase-production-build"`), failures return `null`: empty `generateStaticParams`, fallback chrome (built-in nav, static footer).
  - At runtime, page fetch errors throw, so ISR keeps the stale page (FR-019) and a never-rendered page shows the error page (not cached). A 404 from the API → `notFound()`.
  - Site-chrome errors use the fallback chrome.
- **Why:** the Docker image build and the CI `web` job have no API. A home page that is not prerendered renders on first request and is then cached.
- **Rejected:** a duplicated TS copy of the home composition as fallback content (two sources of truth).

## R9 · Lighthouse measures the real CMS home
- **Decision:** the CI `lighthouse` job runs Postgres and Redis services, `uv sync`, migrate, `seed_cms` and `gunicorn` on :8000, then `pnpm build` with `API_INTERNAL_URL=http://127.0.0.1:8000` (the home is prerendered from the CMS), then the existing `lhci` gates.
- **Rejected:** measuring the fallback (proves nothing); running Lighthouse on the compose CI stack (rebuilds images per leg and serializes with E2E).

## R10 · Admin policy for `/cms-admin/`
- **Decision:** `cms.admin_policy.CmsAdminPolicyMiddleware`, placed after auth/allauth middleware, applies `accounts.policy.staff_admin_allowed()` to every `/cms-admin/` path:
  - 302 to login / 2FA setup / 2FA step, or 403;
  - additionally 403 without `wagtailadmin.access_admin`;
  - 404 for `/cms-admin/users/` and `/cms-admin/groups/` (role rules live in `/admin/`, FR-004).

  Wagtail's login, logout and password views are covered by the same middleware (anonymous → web login).
- **Rejected:** overriding Wagtail views one by one (easy to miss an entry point, e.g. choosers, previews).

## R11 · Roles → Wagtail permissions, moderation
- **Decision:** data migration `cms.0002`:
  - creates the `hi` Locale;
  - grants `access_admin` to Super Admin, Admin, Content Editor and Reviewer;
  - root `GroupPagePermission`:
    - Admin: add, change, publish, bulk_delete, lock, unlock;
    - Editor: add, change;
    - Reviewer: change, publish, lock, unlock;
  - root collection permissions for images and documents (Editor add/change/choose; Reviewer choose; Admin everything);
  - snippet model permissions (Testimonial: Editor add/change; Navigation/Footer/Announcement/SiteSettings: Admin only);
  - deletes Wagtail's default "Editors"/"Moderators" groups when they have no users;
  - repoints the default "Moderators approval" task to Reviewer + Admin.

  Super Admin is `is_superuser` (all rights).
- **Rejected:** a custom workflow (Wagtail's default fits); keeping Wagtail's groups (they would count as staff roles in `holds_staff_role`).

## R12 · Shell JS budget
- **Decision:** chrome data (nav, footer, announcement) is fetched in the server layout and passed as props. `NavLinks` takes `items` instead of resolving `nav.*` message keys, and the built-in `PRIMARY_NAV` remains the fallback. No new client components in the shell. The announcement dismiss is an inline script.
- **Savings if CI reports > 153,600 B:**
  1. Footer language links as plain server `<a>` (drops the `LocaleSwitchLink` client reference from the footer);
  2. `ThemeToggle` icon set trimmed.
- **Rejected:** a client-side site-data fetch (adds JS and CLS).

## R13 · Images
- **Decision:** a shared `ImageBlock` (image chooser + `alt` + `decorative` flag; `clean()` requires alt unless decorative). The API returns `{src, width, height, alt, sources: [{type: "image/avif", srcset}, {type: "image/webp", srcset}]}` from Wagtail renditions (`width-{480,800,1200,1600}`, plus a `format-avif`/`format-webp` filter). The web renders a `<picture>`. Caddy refuses `/media/original_images/*`. Uploads: JPG, PNG, WebP, AVIF ≤ 10 MB (`WAGTAILIMAGES_EXTENSIONS`, `WAGTAILIMAGES_MAX_UPLOAD_SIZE`).
- **Rejected:** `next/image` (client runtime on every page with images; needs a loader for Wagtail); serving originals.

## R14 · Rich text
- **Decision:** a restricted Draftail feature list (h2, h3, h4, bold, italic, ol, ul, link, hr, blockquote). For the API:
  - expand the DB HTML with a custom page-link handler (`href="cms-page:{id}"`);
  - replace those with the page's localized canonical path (`/hi/about` for Hindi);
  - sanitise with `nh3`: allow-listed tags, `href` only, `rel="noopener"` added to external links.
- **Rejected:** returning Wagtail's `expand_db_html` as is (internal links point to Wagtail URLs, not locale paths; no output sanitising).

## R15 · Static files: WhiteNoise in the api container
- **Decision:** `whitenoise` middleware + `CompressedStaticFilesStorage`; the prod image runs `collectstatic` at build time. Caddy keeps routing `/static/*` to the api.
- **Why:** the Wagtail editor is JavaScript-driven (StreamField, choosers, preview panel); the prod/CI images served no static files at all (the Django admin was unstyled). Non-hashed storage needs no manifest, so tests and dev work without `collectstatic`.
- **Rejected:** a shared volume + Caddy `file_server` (one more moving part per environment); hashed manifest storage (breaks tests that render admin templates without `collectstatic`).

## R16 · No client components inside CMS blocks (supersedes the islands in the plan)
- **Finding (CI, after US4):** Next/Turbopack puts every client component reachable from the CMS catch-all route's
  module graph into that route's entry chunk, also through `next/dynamic` from a server component. The video and
  lightbox islands therefore loaded on the home page (+2.2 KB gz: 155,816 B > 153,600 B).
- **Decision:** blocks ship no client components. Gallery lightbox = native `popover` (buttons open, step and
  close; Esc and light dismiss; images load only when opened). Video facade = a real YouTube link upgraded by a
  ~400 B inline script to the youtube-nocookie player on click (same pattern as the announcement dismiss).
- **Trade-off:** no arrow-key navigation inside the lightbox (Previous/Next buttons instead); scripts only run on
  full page loads (after a client-side navigation the video falls back to the YouTube link).
