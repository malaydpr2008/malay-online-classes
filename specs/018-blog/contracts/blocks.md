# Contract: Blocks (slice 018)

## `ArticleBodyBlock` (new stream, `cms/blocks/__init__.py`, OpenAPI component `ArticleBody`)
`rich_text, callout, code, math, table, tabs, figure, video, quote, downloads, faq` (the lesson subset) +
`heading, image_text, gallery, columns, divider, cta_banner, course_carousel, article_list, upi_donation`.
No hero, announcement, continue_learning, stats, testimonials, timeline, feature_grid, path_showcase, qa_highlights,
goal_progress, instructor_spotlight, logo_strip, supporters_wall, contact_map, institute_gallery. Every block keeps its
existing component; headings get ids (`courses.toc.add_heading_ids`) for the table of contents.

## #37 Article list (`article_list`, `cms/blocks/article_list.py`, `blocks/ArticleList.tsx`)
Scaffolded with `/new-cms-block ArticleList`. In `PageBodyBlock` and `ArticleBodyBlock`.

| Field | Type | Rules |
|---|---|---|
| `options` | `CommonOptionsBlock` | shared options |
| `heading` | Char, default "" | optional |
| `source` | choice `latest` · `category` · `tag` · `manual` | default `latest` |
| `category` | snippet chooser `BlogCategory`, optional | required when `source=category` |
| `tag` | snippet chooser `courses.Tag`, optional | required when `source=tag` |
| `articles` | list of page choosers (`blog.ArticlePage`), max 6 | used when `source=manual`, in order |
| `count` | int 3–6, default 3 | |
| `layout` | `grid` · `list` | |
| `more_link` | bool, default True | "More articles" → `/blog`, `/blog/category/{c}` or `/blog/tag/{t}` |

API value: `{ options, heading, layout, cards: ArticleCard[], more: { href, label } | null }` — resolved on the server
(one query, `blog.public.listed(language)`); hand-picked articles that are no longer public are dropped; `cards: []`
→ the component renders nothing (no heading). Server component, no client code, `ArticleCard` with
`prefetch={false}` links. Preview on `/dev/blocks` (each source × layout × theme). Tests: payload per source,
non-public dropped, empty renders nothing (Vitest), gallery snapshot.

## Home default composition
`cms/seed_content.home_body()` gains `article_list` (heading "From the blog" / "ब्लॉग से", latest, 3, grid) before the
Shreeji Tutorials band. Applied by `seed_cms`/`setup_site` only to a home no person saved (017 rule).
