# Contract: Web routes, components and strings (slice 018)

## Routes (`apps/web/src/app/[locale]/(site)/blog/…`, all ISR `revalidate = 300`, `dynamicParams = true`, no build params)
| Route | Reads | Notes |
|---|---|---|
| `blog/page.tsx` | `getBlog`, `getArticles({page:1})` | intro blocks, featured card, chips, tags, grid, pager |
| `blog/page/[n]/page.tsx` | `getArticles({page:n})` | `n` integer ≥ 2 (`1` → redirect `/blog`), past end → `notFound()` |
| `blog/[article]/page.tsx` | `resolveRedirect` → `getArticle` | article page (below) |
| `blog/category/[c]/page.tsx`, `…/page/[n]/page.tsx` | `getArticles({category})` | same list component |
| `blog/tag/[t]/…`, `blog/author/[a]/…` | `getArticles({tag})`, `getArticles({author})` | author header with photo + bio |
| `app/feeds/blog/[locale]/route.ts` | `getFeed` | RSS 2.0; `next.config` rewrites `/blog/feed.xml`, `/hi/blog/feed.xml` |

Every route: `generateMetadata` via `pageMetadata()` (API `seo`, `translations`, `fallback`), JSON-LD (`Blog` +
`BreadcrumbList` on lists; `BlogPosting` with `author`, `datePublished`, `dateModified`, `image`, `inLanguage` on
articles) via `@/lib/jsonld` + `<JsonLd>`. Data through `@/lib/blog` (new; `serverApi()`, cache tag `cms`).

## Article page composition
Header (category, title, dek, authors, dates, reading time) → cover (`priority`) → `FallbackNotice language=` when
`fallback` → two-column on `lg`: sticky TOC aside (server markup + `TocHighlighter`) | body (`BlockStream`, wrapper
`lang={shown_language}`) → tags → `ShareBar` → `LikeButton` → author boxes → related (`ArticleCard` ×3) →
`DiscussionLoader` (kind `article`). Phones: TOC is a `<details>` above the body. `ReaderControls` in the header row.
`ReadingProgress`: server element, CSS scroll-driven animation, hidden where unsupported.

## Components
- `components/blog/ArticleCard.tsx` (server, `data-ui="article-card"`, kit `cardClasses`, `Badge` for the language) —
  the one card everywhere (guard test like `CourseCard`).
- `components/blog/ArticleList.tsx` (grid/list + pager), `Pager.tsx` (numbered links, `aria-current`, first/last,
  ellipsis), `AuthorBox.tsx`, `ArticleHeader.tsx`, `ReadingProgress.tsx` — all server.
- Reused islands: `courses/client/ReaderControls`, `courses/client/TocHighlighter`, `engagement/*`,
  `sharing/client/ShareEnhancer`. ESLint keeps `components/blog/*` out of `blocks/` except `ArticleCard` (allowed for
  block #37) and out of `components/shell/`. `sharing-guards.test.ts` gains the article route.

## Navigation
Header "Blog" after "Answers", phone Menu item — both from the CMS nav (page links); fallback `PRIMARY_NAV` unchanged.

## Strings (`messages/en.json`, `hi.json`, namespace `blog`; server only, not in `CLIENT_NAMESPACES`)
| Key | en | hi |
|---|---|---|
| `title` | Blog | ब्लॉग |
| `intro` | Articles, guides and news from Malay Online Classes | मलय ऑनलाइन क्लासेस के लेख, गाइड और समाचार |
| `featured` | Featured | ख़ास लेख |
| `latest` | Latest articles | नए लेख |
| `categories` / `tags` | Categories / Popular tags | श्रेणियाँ / लोकप्रिय टैग |
| `readingTime` | {minutes} min read | {minutes} मिनट में पढ़ें |
| `published` / `updated` | Published {date} / Updated {date} | प्रकाशित {date} / अपडेट {date} |
| `by` | By {names} | लेखक: {names} |
| `toc` | On this page | इस पेज पर |
| `related` | Related articles | संबंधित लेख |
| `aboutAuthor` | About the author | लेखक के बारे में |
| `moreArticles` | More articles | और लेख |
| `pager.label` / `pager.page` / `pager.previous` / `pager.next` | Pages / Page {n} / Previous / Next | पेज / पेज {n} / पिछला / अगला |
| `empty.title` / `empty.body` / `empty.back` | No articles here yet / … / Back to the blog | यहाँ अभी कोई लेख नहीं / … / ब्लॉग पर वापस |
| `badge.en` / `badge.hi` | English / हिंदी | English / हिंदी |
| `onlyIn.en` / `onlyIn.hi` | This article is available only in English. / … only in Hindi. | यह लेख केवल अंग्रेज़ी में उपलब्ध है। / … केवल हिंदी में … |
| `category.title`, `tag.title`, `author.title` | Articles in {name} / Tagged {name} / Articles by {name} | {name} के लेख / टैग: {name} / {name} के लेख |
| `feed` | Subscribe (RSS) | सदस्यता लें (RSS) |
| `nav.blog` (namespace `nav`) | Blog | ब्लॉग |

`just i18n-check` keeps both files in step.

## Tests
Vitest: `ArticleCard` badge/fallback, `Pager` (ellipsis, aria-current, bounds), `ArticleList` empty, guard tests
(one card, kit-only, no client code in `components/blog/*`, route-local islands only). Playwright (`e2e/blog.spec.ts`,
desktop + phone, en + hi): browse and page, filters, article reading (TOC, text size, related), one-language badges
and notice, likes/comments as a signed-in reader, Writer → Reviewer workflow (`e2e/blog-workflow.spec.ts`), RSS
validity, Article list block on home. `ui-a11y.spec.ts` + `e2e/helpers/routes.ts` gain the blog routes (group `blog`).
