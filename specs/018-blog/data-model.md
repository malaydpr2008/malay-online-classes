# Data Model: Blog (Slice 018)

New app `apps/api/blog/`. Wagtail pages and translatable snippets; existing tables change only where noted.

## BlogIndexPage (Wagtail page, `blog.BlogIndexPage`)
| Field | Type | Rules |
|---|---|---|
| (Page fields) | title, slug `blog`, live, locale, translation_key | one per language; parent `cms.HomePage`; slug `blog` reserved for this type |
| `body` | StreamField `PageBodyBlock` (from `cms.BasePage`) | optional intro above the featured article |
| `social_image`, `noindex` | from `BasePage` | |

`subpage_types = ["blog.ArticlePage"]`. Created as a **draft** by `ensure_blog_pages()` (R13); the Owner publishes it.

## ArticlePage (Wagtail page, `blog.ArticlePage`)
| Field | Type | Rules |
|---|---|---|
| (Page fields) | title, slug, live, go_live_at, first/last_published_at, locale, translation_key, owner | slug unique across both blogs except among versions of one article (R2); reserved slugs: `page`, `category`, `tag`, `author`, `feed` |
| `dek` | Char(240), blank | required to submit/publish (FR-024) |
| `cover` | FK `wagtailimages.Image`, null, PROTECT | required to submit/publish; 16:9 renditions |
| `cover_alt` | Char(200), blank | required with `cover` |
| `body` | StreamField `ArticleBodyBlock` | article block set (FR-010) |
| `category` | FK `BlogCategory`, null, PROTECT | required to submit/publish; translations follow the source (synchronised) |
| `featured` | Bool, default False | panel needs `blog.feature_article` |
| `allow_comments` | Bool, default True | as lessons |
| `social_image` | FK image, null | overrides the drawn card |
| `noindex` | Bool | as `BasePage` |
| `reading_minutes` | PositiveSmallInt, `editable=False` | `max(1, round(words / wpm))`, wpm 200 en / 150 hi, recomputed on every save (FR-007) |
| `published_at` | DateTime, null, `editable=False`, indexed | set once on first publish of the original; translations copy it (R4) |

Indexes: `(published_at DESC, page_ptr_id DESC)`.
Permissions (Meta): `feature_article`.
Child orderables (synchronised across languages):
- **ArticleAuthor**: `page` ParentalKey, `author` FK `Author` PROTECT, `sort_order`; at least one to submit/publish.
- **ArticleTag**: `page` ParentalKey, `tag` FK `courses.Tag` CASCADE, `sort_order`; unique (page, tag).

## BlogCategory (snippet, `TranslatableMixin`)
| Field | Type | Rules |
|---|---|---|
| `name` | Char(80) | translatable; Hindi falls back to English |
| `slug` | Slug(80) | unique per locale, synchronised across languages |
| `description` | Text(300), blank | translatable; list page description |
| `sort_order` | PositiveSmallInt | chip order |

Can't be deleted while a live article uses it (PROTECT + friendly admin message listing the articles, FR-025).

## Author (snippet, `TranslatableMixin`)
| Field | Type | Rules |
|---|---|---|
| `name` | Char(120) | translatable (a Devanagari spelling may differ) |
| `slug` | Slug(80) | unique per locale, synchronised |
| `photo` | FK image, null | square renditions |
| `bio` | Text(400), blank | translatable |
| `user` | FK `accounts.User`, null, SET_NULL, synchronised | staff account that gets comment emails and is pre-selected on new articles; **never** in a public payload (FR-029) |
| `instructor` | FK `courses.Instructor`, null, SET_NULL, synchronised | optional link |

## Groups, workflow and collection (data migration `blog.000x_seed_writer`)
- Group **Writer** (staff; added to `accounts.roles.ALL_ROLES`).
- `GroupPagePermission` on each `BlogIndexPage`: Writer `add`; Content Editor `add`, `change`; Reviewer `change`,
  `publish`.
- `Collection` "Blog" with Writer image/document `add`, `choose`; Writer `choose` on the root collection.
- Model permissions: Writer `view` on `BlogCategory`, `Author`, `courses.Tag`, `videos.VideoAsset`; Content Editor
  `add/change/view` on `BlogCategory`, `Author`; `blog.feature_article` to Content Editor and Reviewer.
- `Workflow` "Article review" with one `GroupApprovalTask` (Reviewer, Admin, Super Admin), linked to the blog
  index pages (`WorkflowPage`), re-asserted by `ensure_blog_pages()` when the pages are created later.

## Changed elsewhere
| Where | Change |
|---|---|
| `search.models.Kind` | + `ARTICLE = "article"` (choices only, no schema change beyond the migration) |
| `engagement.targets` | + kind `article` → original live `ArticlePage` by key; `Target.course = None`; path from `blog.paths` |
| `sharing.cards` | + kinds `article`, `blog` |
| `cms.blocks` | + `ArticleListBlock` (#37) in `PageBodyBlock`; new `ArticleBodyBlock` stream (`BODY_COMPONENTS`) |
| `cms.models.HomePage.subpage_types` | + `blog.BlogIndexPage` |
| `config.settings.base.CELERY_BEAT_SCHEDULE` | + `cms.publish_scheduled` every 60 s |

## States
```
Article: draft ──submit──▶ in review ──approve──▶ live (or scheduled ──go_live_at──▶ live)
                    ▲            │request changes
                    └────────────┘
live ──Writer edits──▶ live + draft revision in review (live text unchanged until approved)
live ──unpublish──▶ draft (leaves lists, search, feed, sitemap; URL "not found")
Blog index: draft (created by setup) ──Owner publishes──▶ live (lists, links, feeds appear)
```
