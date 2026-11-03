# Tasks: Mini-slice 003a (runtime quality)

- [x] T001 Audit: container CPU/memory, web log timings, browser probe (console, network, websockets, overlay) on every
  main page, link crawl, API/worker logs → [spec.md](spec.md) issue table
- [x] T002 FR-1: `app/healthz/route.ts` (no render, no-store), excluded from the proxy matcher and reserved as a CMS
  slug; dev and CI compose healthchecks use it; `WATCHPACK_POLLING` 300 → 1000 ms
- [x] T003 FR-3/FR-2: one shell script `components/shell/enhance-script.ts` (theme + reader size + dismissed
  announcements before first paint; `data-enhance` handlers for tabs, copy, catalog, dismiss, video; delegated gallery
  stepping; MutationObserver for inserted content). Removed every per-block `<script>` (Tabs, Code, VideoEmbed,
  Gallery, AnnouncementBar, CatalogBrowser, lesson reader); `suppressHydrationWarning` on the elements it changes
- [x] T004 FR-4/FR-2: removed `next-themes` (theme logic in the shell script; `ThemeToggle` stores the choice); the
  script ships as a prop of `Providers`, executable only as server HTML (a data block when React creates it)
- [x] T005 FR-5: `GET /api/v1/me/session/` (200, `user` or null, no-store) used by `AccountMenu`; pytest
- [x] T006 FR-6: `LocaleSwitchLink` is a plain link to the final URL
- [x] T007 FR-7: shared `NotFoundContent`; `app/[locale]/not-found.tsx` renders it inside the shell
- [x] T008 Tests: Vitest `enhance-script.test.ts` (theme, size, dismissed style, tabs incl. incomplete-then-complete,
  inserted content, catalog, dismiss); block tests assert no per-block scripts; reader E2E reads the size from `<html>`
- [x] T009 Docs: CLAUDE.md conventions (shell script instead of inline scripts; dev API restart note), 003 research note
- [x] T010 `just verify`, PR, CI green, merge; validation record
