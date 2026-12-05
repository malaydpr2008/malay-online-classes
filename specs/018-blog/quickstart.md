# Quickstart: Blog (Slice 018)

Runs in the server's dev VM (`sudo hc-dev start`, `sudo hc-dev exec malay-online-classes -- just dev-up`).

## 1. Set up

```
just migrate             # blog tables, Writer group, permissions, "Article review" workflow, Blog collection
just seed-cms            # creates /blog en + hi as DRAFTS (as production's setup does); home gains "From the blog"
just seed-blog           # dev/CI: publishes both blogs; categories, authors, ~30 articles (en-only, hi-only,
                         # bilingual, featured, scheduled +10 min), writer@seed.example.com (Writer, TOTP seeded)
just seed-blog --volume 5000   # timing only: thousands of articles in both languages
just gen-client          # after API changes
```

Expected: before `seed-blog`, `/blog` is 404 and no header/Menu link shows; after it, `/blog` and `/hi/blog` answer 200
and "Blog" sits after "Answers" in the header and in the phone Menu.

## 2. Scenarios to check

| # | Scenario | Expected | Proof |
|---|---|---|---|
| 1 | `/blog` desktop + phone | intro, featured card, chips, tags, 12 cards, numbered pager | E2E `blog.spec.ts` |
| 2 | `/blog/page/2`, `/blog/page/1`, `/blog/page/999` | next 12 · redirect to `/blog` · 404 | E2E + pytest |
| 3 | Open an article | header facts, cover, TOC (sticky desktop, `<details>` phone), progress bar, text size remembered, tags, share, likes, author box, 3 related, discussion | E2E |
| 4 | Hindi-only article on `/blog`; English-only on `/hi/blog` | "हिंदी" / "English" badges; other-language URL shows the article + notice; no hreflang to the missing version | E2E + pytest |
| 5 | Category, tag, author pages; one with no articles | filtered paged lists; empty state with "Back to the blog" | E2E + pytest |
| 6 | `/blog/feed.xml`, `/hi/blog/feed.xml` | valid RSS 2.0, 50 items of that language | E2E (XML parse) + pytest |
| 7 | Writer signs in (2FA), new article "From template: Tutorial", fills, submits | body prefilled; submit refused while cover/alt/category/author missing; then "In review"; cannot publish; other writers' articles not openable; no other menus | E2E `blog-workflow.spec.ts` + pytest permissions |
| 8 | Reviewer: dashboard count, request changes, then approve with a go-live in 2 min | count shows; Writer sees comment; article appears ≤ 2 min after go-live | E2E + pytest (`publish_scheduled` task) |
| 9 | Writer edits the live article | site unchanged until approved | pytest |
| 10 | Signed-in reader likes + comments; comment holds on a listed word; author gets the email (Mailpit) | slice 006 behaviour on kind `article` | pytest + E2E |
| 11 | Global search "study maths" / a Hindi word | article rows, labelled; draft articles never | pytest + E2E |
| 12 | Share link preview (`just og-check`, `just share-tunnel` at wrap-up) | article card in its language; uploaded social image wins | pytest + manual |
| 13 | Unpublish the blog (en) | `/blog` 404, header link gone, home row gone, sitemap/feed empty for en | pytest + E2E |
| 14 | `just blog-load` (after `--volume 5000`) | list page 1 vs 400 vs category within 20 % of the 50-article timings | `validation.md` |

## 3. Checks

```
just verify --fast       # while iterating
just verify              # before pushing (adds E2E)
just ui-shots blog       # owner review screenshots (.verify/ui-shots/)
```
Lighthouse legs `blog-en`, `blog-hi`, `article` run in CI (`full-ci` label).
