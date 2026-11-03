# Mini-slice 003a: Runtime quality fixes (after slice 003)

**Branch**: `003a-runtime-quality` · **Created**: 2026-11-03 · **Status**: Implemented

**Input**: "Whenever we open a page it does a lot of rendering and compiling and takes a long time to load; it is
permanently compiling at the bottom of the screen and we also have some issues. Check all present issues and the
slow runtime, repair all of them, and leave no gaps, errors or inconsistencies before moving ahead."

## Audit (2026-11-03, dev stack, Chromium through Caddy :8080)

| # | Issue | Evidence | Root cause |
|---|---|---|---|
| 1 | Every page took **12–20 s** in dev, even when already compiled | browser probe; web log: each render ~4 s, `proxy.ts` ~2.3 s | the web container sat at **103 % CPU / 3.4 GB idle**: its healthcheck rendered the home page every 10 s (a ~4 s dev render each), and webpack polled every source file over the Windows bind mount every 300 ms |
| 2 | "1 Issue" badge: hydration mismatch on `/courses`, subject pages, `/dev/blocks` | React: "attributes of the server rendered HTML didn't match" on the catalog `<form>` | inline enhancement scripts changed attributes (`data-ready`, `hidden`, `role`…) before React hydrated |
| 3 | Enhancements silently missing after client-side navigation (lesson tabs, code copy, catalog auto-apply, video facade, gallery stepping) | inline `<script>` in blocks | React never runs `<script>` tags it inserts itself (and warns in dev) |
| 4 | "Encountered a script tag while rendering React component" on 404s | dev console | Next 16 sends `notFound()` responses as a client-rendered error shell here; next-themes' theme `<script>` was created by React in the browser |
| 5 | Two `GET /_allauth/browser/v1/auth/session` → **401** per page, logged as console errors | network log | the header asked allauth's session endpoint, which answers 401 for every visitor (twice in dev: StrictMode) |
| 6 | Language switch links to `/en/...` → 307 redirect hop | link crawl | next-intl's `Link` prefixes the default locale when switching to it |
| 7 | Dev API stayed down after a branch switch (`ECONNREFUSED api:8000` in the web app) | API log: ImportError during a half-applied checkout | Django's dev autoreloader keeps waiting for a *further* file change after a failed reload |
| 8 | Dev-only "preloaded but not used" warnings (font, `not-found.css`) | console | dev server artefact (slow dev loads; dev CSS preloads); production HTML has neither preload |

## Requirements

- **FR-1** The dev web server must idle near 0 % CPU; its healthcheck must not render pages (`/healthz`).
- **FR-2** No hydration-mismatch, script-tag or other console errors/warnings on any page in normal use (dev and prod),
  except the 404 page's own 404 status line and the dev-only preload notices of issue 8.
- **FR-3** Every progressive enhancement (tabs, code copy, catalog auto-apply, announcement dismiss, video facade,
  gallery stepping, theme, reader text size) works on full page loads **and after client-side navigation**, keeps
  working without JavaScript as plain HTML, and adds no client components to CMS blocks (002 R16).
- **FR-4** The home page JS budget (153,600 B, CI) must not grow; the theme must still apply before first paint.
- **FR-5** Visitors' header sign-in check must not produce 401s.
- **FR-6** The language switch links straight to the final URL.
- **FR-7** 404s render the bilingual not-found page inside the site shell (header, navigation, language).

## Success criteria

- **SC-1** Dev: idle web CPU < 10 %; an already-compiled page loads in < 2 s.
- **SC-2** Browser probe of every main page (en/hi, catalog with filters, course, lesson, paths, subject, 404,
  login, gallery) plus a client-side navigation: zero console errors/warnings except issue 8 and the 404 status.
- **SC-3** Home JS (CI) ≤ 153,600 B; all CI gates green; `just verify` passes.

## Out of scope

The client-rendered 404 *shell* itself (Next 16 behaviour for `notFound()` with this layout structure; status 404,
`noindex` and content are correct once JavaScript runs).
