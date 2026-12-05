# Implementation Plan: Blog (Slice 018)

**Branch**: `018-blog` | **Date**: 2026-12-05 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/018-blog/spec.md`

## Summary

A new `blog` app adds `BlogIndexPage` (one per language, a **draft** until the Owner publishes it) and `ArticlePage`
(dek, cover, article block set, category, tags, ordered authors, derived reading time), with translatable
`BlogCategory` and `Author` snippets. Articles may exist in one language only (ADR-0016): lists show every article once,
in the reader's language or with a language badge. A **Writer** role writes and submits; the **"Article review"**
Wagtail workflow lets Reviewers approve, and a beat task publishes scheduled articles. The web gets ISR routes for
`/blog`, path-paged lists (`/blog/page/N`, category, tag, author), the article page (reusing the lesson reader's TOC,
text size, likes, share and discussion islands) and RSS feeds. Articles join engagement (kind `article`), search,
share cards, the sitemap, and block **#37 Article list**, which also puts "From the blog" on the default home page.

## Technical Context

**Language/Version**: Python 3.13, TypeScript strict

**Primary Dependencies**: Django 5.2, DRF, drf-spectacular, Wagtail 8.1 (pages, snippets, workflows, scheduled
publishing), wagtail-localize, Celery beat; Next.js 16, next-intl (all existing). **No new dependency.**

**Storage**: PostgreSQL: new tables `blog_blogindexpage`, `blog_articlepage`, `blog_articleauthor`, `blog_articletag`,
`blog_blogcategory`, `blog_author`; data migration for the Writer group, page/collection permissions and the workflow;
`search` Kind choice. Redis unchanged.

**Testing**: pytest (API, permissions, workflow, public rules, volume query counts), Vitest (components, guards),
Playwright + axe (`blog.spec.ts`, `blog-workflow.spec.ts`, a11y routes), Lighthouse CI (3 new legs), `just blog-load`

**Target Platform**: Docker in the server's dev VM; production on the home server (deploys `main` after green CI)

**Project Type**: Web application (`apps/api`, `apps/web`, `packages/api-client`)

**Performance Goals**: home JS unchanged; `/blog`, `/hi/blog` and an article LCP ≤ 2.0 s, CLS ≤ 0.1 (gating legs);
list API time at 5,000 articles within 20 % of 50 articles; constant query count per list request

**Constraints**: blocks and list components are server-only; article page islands are the existing route-local
ones; kit + tokens only; `Link prefetch={false}` on cards; data only via `@/lib/blog`; no public payload exposes an
author's account; production gets a draft blog and no demo articles

**Scale/Scope**: 6 stories, 39 FRs; 1 app, 2 page types, 2 snippets, 1 role, 1 workflow, 1 block, 1 stream, 4 API
endpoints, 9 web routes + 1 feed handler, 3 Lighthouse legs

## Constitution Check

*Gate: passed before Phase 0, re-checked after Phase 1 design.*

| Principle | How this slice complies | Status |
|---|---|---|
| I. API-first, one backend | Lists, language selection, related, reading time, feed items, cards and permissions are decided in the API ([contracts/api.md](contracts/api.md)); the web renders | ✅ |
| II. Vertical slices | Spec Kit flow on `018-blog`; each story demoable with `just seed-blog` | ✅ |
| III. Test-first where it matters | Public rules, language selection, permissions/workflow, required fields, scheduled publish and payload privacy get pytest first; every story has E2E | ✅ |
| IV. Bilingual, structured | One-language articles by explicit decision (ADR-0016), still structured (shared key, translations); all strings en + hi; one block = one component | ✅ (ADR-0016) |
| V. Premium, accessible, fast | Kit + tokens; axe on every blog route en/hi × light/dark; ISR with path paging; zero client JS on lists; 3 gating Lighthouse legs | ✅ |
| VI. Secure, private | Writers limited to their own pages (Wagtail `add`), staff 2FA, review before publish; author accounts never public; comments keep short names; audit via Wagtail logs | ✅ |
| VII. Self-hosted | Feeds, cards, search in-house; scheduled publishing on the existing beat | ✅ |
| VIII. Simplicity | Reuses Wagtail workflows, course Tag, reader islands, engagement, search, cards; no new dependency | ✅ |
| IX. Automate | `/new-api-resource` for the blog API, `/new-cms-block` for #37; `just seed-blog [--volume]`, `just blog-load`; ui-shots group `blog` | ✅ |

Post-design re-check: no new violations.

## Complexity Tracking

| Deviation | Why needed | Simpler alternative rejected because |
|---|---|---|
| One-language articles break the English-tree rule (ADR-0016) | Owner decision 2026-12-05: Hindi-first writers | English-source stubs would publish empty or machine-made English |
| Symmetric language selection in `blog.public` (not `courses.public.localized_pages`) | lists must pick per article between two possible originals | the English-only helper can't show a Hindi original on `/blog` |
| Bulk volume seed bypassing `add_child` | 5,000 pages via treebeard one by one takes too long for a timing check | timing on 50 articles doesn't prove SC-001/SC-002 |

## Project Structure

### Documentation (this feature)

```text
specs/018-blog/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md (next)
├── contracts/api.md · contracts/blocks.md · contracts/web.md
└── checklists/requirements.md
docs/adr/0016-one-language-articles.md
```

### Source Code (repository root)

```text
apps/api/
├── blog/                         # new app
│   ├── models.py                 # BlogIndexPage, ArticlePage (+ArticleAuthor, ArticleTag), BlogCategory, Author
│   ├── forms.py                  # ArticlePageForm: "Start from" template, slug check across blogs, required-at-submit
│   ├── public.py                 # live rules, listed(language), original(), filters (R2, R13)
│   ├── paths.py · templates.py · content.py (ensure_blog_pages, workflow/permission assertions)
│   ├── api.py · serializers.py · views.py · urls.py   # /api/v1/blog/… (contracts/api.md)
│   ├── signals.py                # reading_minutes, published_at, redirects, search, revalidate
│   ├── wagtail_hooks.py          # snippets, menu, attention kind `article_review`, featured permission panel
│   ├── management/commands/seed_blog.py  # dev/CI; --volume N (bulk)
│   ├── migrations/               # 0001 models, 0002 Writer group + permissions + workflow + collection
│   └── tests/                    # test_public, test_api, test_permissions, test_workflow, test_forms, test_seed, test_volume
├── accounts/roles.py             # WRITER
├── cms/blocks/article_list.py · cms/blocks/__init__.py (ArticleBodyBlock, #37) · cms/models.py (HomePage subpages)
├── cms/seed_content.py · cms/management/commands/seed_cms.py  # blog draft, nav page links, home "From the blog"
├── cms/tasks.py                  # publish_scheduled (beat)
├── courses/redirects.py          # article renames/moves recorded
├── engagement/targets.py · engagement/tasks.py · templates  # kind `article`, notify linked authors
├── search/models.py · documents.py · results.py · related.py # kind `article`
├── sharing/cards.py · render.py · sitemap.py                 # kinds `article`, `blog`; section `blog`
├── workspace/menu.py             # Blog group
└── config/settings/base.py       # beat entry; INSTALLED_APPS += blog

apps/web/src/
├── app/[locale]/(site)/blog/     # page, page/[n], [article], category/[c](/page/[n]), tag/…, author/…
├── app/feeds/blog/[locale]/route.ts · next.config.ts (rewrites)
├── components/blog/              # ArticleCard, ArticleList, Pager, ArticleHeader, AuthorBox, ReadingProgress
├── components/courses/FallbackNotice.tsx  # language argument
├── blocks/ArticleList.tsx · blocks/registry.ts · blocks/fixtures.ts
├── lib/blog.ts · lib/jsonld.ts (blog, blogPosting) · lib/sitemap.ts (section)
└── messages: en.json, hi.json (namespace `blog`, `nav.blog`)

apps/web/tests/unit/  article-card · pager · article-list-block · blog-guards
apps/web/e2e/         blog.spec.ts · blog-workflow.spec.ts · helpers/routes.ts (group `blog`)
.github/workflows/ci.yml + scripts/gate/steps.sh   # seed-blog on the CI stack; Lighthouse legs blog-en, blog-hi, article
justfile                          # seed-blog, blog-load
docs/                             # 02, 03, 04, 05, 06 (status), 08 (018 status), CLAUDE.md (slice 018 section)
```

**Structure Decision**: the `blog` app owns its content types, rules, API and seeds; the shared systems (engagement,
search, sharing, workspace, CMS blocks) gain a kind or a section through their existing extension points.

## How each acceptance criterion is proven

| Spec item | Proof |
|---|---|
| US1, FR-001–011 | pytest `test_api` (home payload, paging, page past end, order, detail fields, toc ids, reading time, related excludes self, redirects); Vitest `pager`, `article-card`; E2E `blog.spec.ts` desktop + phone (browse, page 2, article reading, TOC, text size remembered, related) |
| US2, FR-018–026, SC-003, SC-007 | pytest `test_permissions` (Writer: create, own-only edit, no publish, no other area, no featured), `test_workflow` (submit → task, request changes, approve, live edit stays in review), `test_forms` (required at submit/publish, template fill, slug rule), `cms.tasks.publish_scheduled` test; E2E `blog-workflow.spec.ts` (Writer with TOTP → Reviewer) |
| US3, FR-012–017, SC-004 | pytest `test_public` (listed() per language for en-only, hi-only, bilingual; original(); fallback detail; translations live only; slug uniqueness); E2E badges, notice, hreflang tags |
| US4, FR-003, FR-034 | pytest filters, empty filter, unknown 404, feed 50 per language; E2E list pages, RSS parse |
| US5, FR-027–029 | pytest engagement kind `article` (like, comment, threshold, moderation), `notify_owners` (linked authors only, never self), payload allow-list (no `user`/email); E2E like + comment on an article |
| US6, FR-030–033 | pytest block payload per source, non-public dropped; search kind article (index, public subset, rows); cards resolve; sitemap section; Vitest block renders nothing when empty; E2E block on home, search finds an article |
| FR-035, FR-038–039 | pytest `test_seed`/`ensure_blog_pages` (draft created once, never published or changed later; workflow assigned), draft blog → API 404 + nav link omitted + home row empty; E2E header/Menu link appears after publish |
| FR-036, SC-005 | `just i18n-check`; axe on blog routes en/hi × light/dark; `ui-kit-guard`, `ui-tokens-guard`, `blog-guards`; `/ui-review /blog` and an article |
| FR-004, SC-001–002 | `test_volume` (query count constant 12 vs 500 articles); `just blog-load` at 50 vs 5,000 recorded in `validation.md`; Lighthouse legs `blog-en`, `blog-hi`, `article` gating |
| FR-022, SC-006 | beat task test (due page published, revalidation and search signals fire); E2E with a 2-minute go-live |
| FR-037 | `seed_blog` refuses production (`core.seeding.refuse_in_production`); idempotent; `--volume` count test |

## Performance budgets

- **Home JS:** unchanged. Block #37 and `ArticleCard` are server components (a registry entry); the nav link is data;
  nothing is added to the shell or `CLIENT_NAMESPACES` (the `blog` namespace is server-only).
- **Lists:** zero client components, ISR per path page, 12 cover renditions sized by `sizes`; first card image is not
  `priority` (the LCP on `/blog` is the featured card's image, which is). Pager is links.
- **Article:** cover is the LCP image (`priority`); islands are those of the lesson page minus the player
  (ReaderControls, TocHighlighter, LikeButton, ShareEnhancer, DiscussionLoader with lazy `import()`); reading progress
  is CSS only.
- **API:** filtering and paging in the database (R2–R4); one query for cards plus prefetches for authors/categories;
  related articles from the search index (no full scans).
- **CI:** three gating Lighthouse legs; `scripts/gate/steps.sh` mirrors any new CI step (`check-gate-parity`).

## Production and coordination

- `setup_site` (every deploy, home-cloud Contract 7) gains `ensure_blog_pages()`: creates `/blog` en + hi as drafts,
  asserts the workflow, adds the Blog page link to a nav that lacks it, applies the home default only to a never-saved
  home. Nothing goes public until the Owner publishes the blog in `/cms-admin/`.
- The new beat entry runs in production's existing `beat` service (no server change). A Log entry in home-cloud
  `docs/07-coordination.md` records the new role, the beat task and that the blog starts as a draft.
