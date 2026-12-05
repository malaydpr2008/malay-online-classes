# Contract: Blog API (`/api/v1/blog/…`)

Public, read-only, anonymous, `Cache-Control` as other CMS reads; documented in OpenAPI (drf-spectacular) and
generated into `@moc/api-client` (`just gen-client`). `locale` is `en` | `hi` (default `en`). Every read goes through
`blog.public`: a live article in a live blog (R13). Unknown or non-public → 404.

## Shared shapes
```ts
ArticleCard = {
  key: uuid;                      // translation_key (engagement, search, likes)
  slug: string; path: string;     // path in the shown language, e.g. "/hi/blog/x" or "/blog/x"
  title: string; dek: string;
  cover: Image | null;            // 16:9 renditions + alt
  category: { slug, name } | null;
  authors: { slug, name, photo: Image | null }[];
  published_at: datetime; reading_minutes: number;
  shown_language: "en" | "hi";
  fallback: boolean;              // true → show the language badge (FR-013)
  like_count: number | null;      // likes.public_count
}
AuthorPublic = { slug, name, photo, bio }                 // never user / instructor ids, never email (FR-029)
Page<T> = { count: number; page: number; pages: number; results: T[] }
```

## GET `/blog/?locale=`
Blog home: `{ title, intro: PageBody, featured: ArticleCard | null, categories: {slug,name,count}[] (≤12, by
sort_order), tags: {slug,name,count}[] (10 most used), seo, translations, feed_url }`.
404 while the blog in `locale` is not live.

## GET `/blog/articles/?locale=&page=&category=&tag=&author=`
`Page<ArticleCard>` (12 per page, `published_at DESC`), plus `filter: null | { kind: "category"|"tag"|"author",
slug, name, description?, author?: AuthorPublic, seo }`. At most one filter. `page` past `pages` → 404; unknown
filter → 404; a known filter with no live articles → `count: 0` (the empty state, FR-003 scenario 3).

## GET `/blog/articles/{slug}/?locale=`
`ArticleDetail = ArticleCard & { body: ArticleBody (headings with ids), toc: {id,text,level}[],
updated_at: datetime | null, tags: {slug,name}[], authors: AuthorPublic[], allow_comments: boolean,
original_language: "en"|"hi", translations: {locale, path}[] (live versions only), related: ArticleCard[3], seo }`.
`fallback: true` when served in the other language (R2). A renamed/moved slug → 404 here; the web calls
`/redirects/resolve/` first (existing).

## GET `/blog/feed/?locale=`
`{ title, link, description, items: { title, link, dek, published_at, authors: string[], category: string }[] }` —
the latest 50 live articles **in that language** (originals and translations; no fallbacks).

## Changes to existing endpoints
| Endpoint | Change |
|---|---|
| `/me/likes/{kind}/{key}/`, `/engagement/{kind}/{key}/…` | `kind` accepts `article` |
| `/search/?q=&kinds=` | rows of kind `article` (`ArticleCard` fields + `kind`) |
| `/seo/sitemap/` and `/seo/sitemap/{section}/{page}/` | + section `blog` |
| `/og/{kind}/{key}/{locale}-{version}.jpg` | + kinds `article`, `blog` |
| `/cms/pages/resolve/` | `HomePage` bodies may contain `article_list` blocks (resolved cards) |
| `/cms/site/` | nav and footer page links to a non-live blog are omitted (existing rule, now covering the blog) |

## Tests (pytest, `blog/tests/test_api.py` and the touched apps)
- list paging (12, page past end 404, stable order), each filter, empty filter, unknown filter 404;
- language selection: en-only, hi-only, bilingual in both lists; badges; detail fallback; translations only live;
- draft blog → every endpoint 404, Article list block empty, sitemap and feed empty;
- no author `user`, email or instructor id in any payload (allow-list snapshot);
- query count of the list endpoint is constant for 12 or 5,000 articles (`django_assert_max_num_queries`).
