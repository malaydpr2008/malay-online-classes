# Validation Record: Mini-slice 003a (runtime quality)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-1 dev idle CPU; warm page load | < 10 % CPU; < 2 s | web container **103 % → 2.8 % CPU**, **3.4 GB → 540 MB** RAM idle. Page loads (Chromium via Caddy): before **12–20 s** on every visit; after: first visit (route compile) 2.5–8 s, later visits **1.1–1.2 s** (TTFB 0.24–0.32 s) | ✅ |
| SC-2 clean console | 0 errors/warnings except the 404 status line and dev preload notices | probe of `/`, `/hi`, `/courses`, `/hi/courses?format=text`, a course, a lesson, a path, a subject, a 404, login, `/dev/blocks`, `/legal/privacy` and a client-side navigation course → lesson: **no hydration mismatches, no script-tag warnings, no 401s, no failed requests**; lesson mobile tabs enhanced after client navigation (`role="tablist"`). Remaining: dev-only "preloaded but not used" (font, `not-found.css`); production HTML preloads neither | ✅ |
| SC-3 budgets and gates | home JS ≤ 153,600 B; CI green; `just verify` | local gzip measure of home scripts **190,286 → 189,261 B (−1,025 B)** with next-themes removed (CI: **153,546 → 152,520 B**, headroom 54 → 1,080 B; LCP 0.91 s); `just verify`: API **529**, web **242**, Playwright **162 passed** (40 skipped by design); CI: see PR | ✅ |

## Issues closed (spec.md table)
1 dev slowness/CPU · 2 hydration mismatches · 3 enhancements lost after client-side navigation · 4 script-tag warning
on 404s · 5 anonymous 401s · 6 `/en` redirect hop · 7 dev API stuck after a branch switch (documented recovery in
CLAUDE.md; root cause is Django's dev autoreloader) · 8 dev-only preload notices (documented, not a production issue).

## Follow-up after merge
Switching to `main` after the merge left the web compiler at ~90 % CPU (polling webpack doesn't settle after a mass file
change) and the API reloader down. A restart clears both (fresh container with 14 routes compiled: steady ~12–14 %,
brief spikes on rescans): `just dev-restart`, documented in CLAUDE.md.

## Decisions
- One shell script with `data-enhance` handlers instead of per-block inline scripts; its text is a `Providers` prop
  (HTML, not the JS budget) and executable only as server-rendered HTML.
- next-themes replaced by a few lines in that script (theme before first paint, system changes, other tabs).
- `/api/v1/me/session/` answers 200 for visitors; sign-out still uses allauth.
- The 404 response is still a client-rendered shell (Next 16 behaviour for `notFound()` with a `[locale]` root
  layout); status 404 and `noindex` are correct and the page now shows inside the site shell.
