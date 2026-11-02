# Contract: Web routes & shell behaviour (Slice 000)

## Locales
| Locale | Prefix | `<html lang>` | Default |
|---|---|---|---|
| English | none (`/`) | `en` | ✅ |
| Hindi | `/hi` | `hi` | |

- Detection runs on the **first visit to `/` only**, in this order: the `NEXT_LOCALE` cookie, then `Accept-Language`. If the result is `hi`, redirect to `/hi`. Deep links are **never** redirected because of `Accept-Language`, so shared URLs stay stable.
- Switching language keeps the path (`/x` ↔ `/hi/x`) and sets the `NEXT_LOCALE` cookie for 1 year.
- The cookie always holds the language the visitor last *viewed*. The proxy writes it on full page loads (`Sec-Fetch-Dest: document`), and `LocaleSwitchLink` writes it on client-side switches. Link prefetches never change it. It is only written when it changes, so English visitors without a cookie get responses with no `Set-Cookie` that can be cached.
- Every page emits `<link rel="alternate" hreflang="en|hi|x-default">`.
- An unknown locale prefix (e.g. `/fr/...`) is treated as a normal path, so it returns the 404 page.

## Routes
| Path (en) | Path (hi) | Renders | Status |
|---|---|---|---|
| `/` | `/hi` | Home placeholder: hero (headline, subline, 2 CTAs → `/courses`, `/institute`) plus a "coming soon" strip | 200 |
| `/courses`, `/answers`, `/institute`, `/donate`, `/me/learning`, `/auth/login` | `/hi/...` | Coming-soon page: section title, short message, link home | 200 |
| any other path | `/hi/...` | Branded **bilingual** not-found page (English + Hindi message, links to both home pages). It is static and fully server-rendered, so it works without JavaScript. It has no site header, because Next 16 only server-renders a 404 that reads no request data | 404 |

The coming-soon paths are a **config list** in `src/config/upcoming-routes.ts`. Later slices remove entries as their features ship.

## Shell elements (all text comes from the message files)
| Element | Behaviour |
|---|---|
| Skip link | The first focusable element: "Skip to content" → `#main` |
| Header | Wordmark → `/`; nav: Courses, Answers, Institute, Donate; LanguageToggle; ThemeToggle; "Sign in" button → `/auth/login` |
| Mobile (≤ 768 px) | Header nav collapses into the Menu sheet. Bottom tab bar: Home, Courses, Answers, My Learning, Menu. `main` gets bottom padding equal to the tab bar height plus the safe-area inset |
| ThemeToggle | Selects light / dark / system, stored in localStorage under `theme`. No flash on load |
| LanguageToggle | Shows "हिन्दी" on en pages and "English" on hi pages, with `hreflang` set on the link |
| Footer | About text, nav links, social placeholders, © year, language links. **Dev only:** a `DevStatus` badge (green/amber/red from `/api/v1/health/` via `@moc/api-client`, polled every 15 s; the code is excluded from production builds) |
| Active nav | `aria-current="page"` on the current section |

## Message key namespaces (minimum)
`common.*` (siteName, skipToContent, signIn, menu, close), `nav.*` (home, courses, answers, institute, donate, myLearning), `theme.*` (light, dark, system, toggle), `language.*` (switchTo, en, hi), `home.*` (heroTitle, heroSubtitle, ctaBrowse, ctaInstitute, comingSoonStrip), `comingSoon.*` (title, body, backHome), `notFound.*` (title, body, backHome), `footer.*` (about, rights, devStatus.ok, devStatus.degraded, devStatus.down, devStatus.unavailable).

`en.json` and `hi.json` MUST have identical key sets. CI checks this.
