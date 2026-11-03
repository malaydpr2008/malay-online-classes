# Contract: Web routes (changes in slice 002)

| Route | File | Rendering | Notes |
|---|---|---|---|
| `/`, `/{path}` (+ `/hi/...`) | `app/[locale]/[[...slug]]/page.tsx` | ISR (`revalidate = 300`, tag `cms`), `dynamicParams = true`; static params from `/pages/paths/` (empty if the API is unreachable at build) | Order: CMS page → upcoming section ("coming soon", `config/upcoming-routes.ts`) → `notFound()`. Replaces `app/[locale]/page.tsx` and `app/[locale]/[...slug]/page.tsx` |
| `/legal/privacy`, `/legal/terms` | (removed static pages) | via the catch-all | seeded Legal pages; the sign-up links are unchanged |
| `/cms-preview?content_type&token` (+ `/hi/cms-preview`) | `app/[locale]/cms-preview/page.tsx` | `force-dynamic`, `noindex`, `no-store` | "Preview expired" state on 404 |
| `/dev/blocks` (+ `/hi/dev/blocks`) | `app/[locale]/dev/blocks/page.tsx` | static | 404 unless `NEXT_PUBLIC_DEV_ROUTES=true` (dev compose and the CI stack set it; the Lighthouse/prod builds don't) |
| `POST /cms-revalidate` | `app/cms-revalidate/route.ts` | route handler | internal only (contracts/revalidation.md) |

Metadata per CMS page: `title` = `seo.title || title`, `description`, `robots` noindex when `seo.noindex` or fallback, `alternates` (`localeAlternates`), Open Graph image = `seo.image`.

Fallback page (`fallback: true`): a Hindi notice `cms.fallbackNotice` above the content, and the content wrapper has `lang="en"`.

Shell: `LocaleDocument` fetches `getSiteChrome(locale)` and passes `navigation`, `footer`, `announcement` and `settings` to `SiteShell`. On failure it uses the built-in `PRIMARY_NAV` and the current static footer.
