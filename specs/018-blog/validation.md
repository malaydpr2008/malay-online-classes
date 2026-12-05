# Validation Record: Blog (Slice 018)

## Summary: success criteria (2026-12-05)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 speed at 5,000 articles | `/blog`, page 400, a category, an article: LCP ≤ 2.0 s, CLS ≤ 0.1 (throttled phone); home JS budget | Local Lighthouse (real devtools throttling, mobile, 3 runs, median) on the CI stack with 4,980 public articles: `/blog` 995 ms, `/blog/page/400` 963 ms, `/blog/category/study-tips` 989 ms, `/blog/how-to-study-maths` 936 ms; CLS ≤ 0.006. CI gates `blog-en` and `blog-hi` on every budget. **The article page loads 161,204 B of script** (CI, against 153,600 B): the lesson's reader, like, discussion and share islands add one 8.3 KB gz chunk over a home page at 153,563 B. Owner decision 2026-12-05: the `article` leg keeps the LCP, CLS and score gates and reports script size (`script_report`), like the lesson and question pages | ⚠️ partly (lists met; article script size reported) |
| SC-002 lists at volume | list pages at 5,000 articles within 20 % of 50 (server) | Query counts identical (25 per list page, 29 blog home). Median times 50 → 4,980 articles: English list page 1 151 → 142 ms, Hindi list 142 → 174 ms (+23 %), category list 133 → 167 ms (+26 %), blog home 107 → 140 ms (+31 %). Run-to-run noise was up to ±60 % (tests ran in the same VM). What still grows is one narrow scan (~18 ms) for the one-row-per-article language rule; cache hits, which readers get, are flat | ⚠️ partly (English lists met; three reads 23–31 % over, inside the noise) |
| SC-003 Writer → Reviewer | write and submit < 15 min, approve < 2 min, on `/blog` at once | The flow is covered by E2E `blog-workflow` (a Writer drafts from a template, can submit, has no Publish) and pytest `test_workflow` (submit, Reviewer approves or asks for changes, the article is public at once). The Owner's timed, untrained run has **not been done yet** | ⏳ Owner |
| SC-004 en / hi / both | each appears right in both lists, badge and notice, no hreflang to a missing version | pytest `test_public` (one row per article in each language, fallback, draft Hindi blog) and `test_api` (`translations`); E2E `blog.spec` (language badge in each list, Hindi-only notice and canonical, `hreflang` for both versions only on the bilingual article, feeds per language) | ✅ |
| SC-005 UI review + axe | every new route, en/hi × light/dark, 0 violations | `ui-a11y` runs axe on every blog route (`ALL_ROUTES`) in en/hi × light/dark: pass. `just ui-shots blog`: 56 screenshots. `/ui-review` of `/blog` and an article: pass after one fix (article body blocks had no vertical rhythm) | ✅ |
| SC-006 scheduled go-live | live within 5 minutes | `cms.publish_scheduled` runs from beat every minute (pytest `test_scheduled`: due articles go live and later ones wait; the task runs every minute) | ✅ |
| SC-007 Writer limits | can't publish, open another writer's article or reach other admin areas | pytest `test_permissions` (own articles only, no rights outside the blog, admin pages, submit not publish, kept out without 2FA); E2E `blog-workflow` (no Publish for the Writer) | ✅ |

**Test totals:** API pytest **1,727 passed**, 10 skipped, 0 failed (full suite in the dev VM, across the
wrap-up runs; the two index shifts found by the full run were fixed and rerun). Web Vitest **651 passed**.
New API tests under `blog/tests/` (models, public rules, API, forms, permissions, workflow, scheduled, attention,
engagement, search, related, cards, sitemap, block #37, home and nav, seed, volume, setup). New E2E: `blog.spec.ts`
(lists, article, languages, feeds, likes and comments, nav, home row) and `blog-workflow.spec.ts`; updated
`cms-blocks` (35 block types), `cms-home`, `home-band`, `routes.ts` (group `blog`).

## Local E2E run (dev VM + host browser)

Same method as slice 017: the CI stack in the dev VM (`docker compose -p moc-ci … up --build`), Playwright on the
host through port forwarders that keep the CI URLs (`127.0.0.1:8090`, `:8026`).

| Run | Result |
|---|---|
| Full suite, desktop Chromium, 2 workers | **465 passed**. 20 failures were environmental (specs that call `docker compose exec`; the host has no docker CLI for the VM's stack); 1 timing check passed when rerun alone. Mobile WebKit can't launch on the host (missing libraries, no `sudo`) |
| Real failures found and fixed | Hindi blog showed the title "Blog" (title saved only in the revision); search answered a nonsense query (seed filler text embedded too close to it); cold first list request timed out (renditions; `seed_blog` now warms them); the CI API turned unhealthy while the longer seed ran (`start_period: 300s`); `ui-shots` had no `blog` group; expected home order and block count |

Mobile WebKit and the `desktop-chrome` project run in GitHub CI (label `full-ci`): § CI.

## Volume timings (`manage.py blog_timing`, CI stack, cache misses, median of 5)

Median of 5 requests per read; each cell is the median of three `blog_timing` runs. The 50-article column is
the same rebuilt stack before `seed_blog --volume 4950`.

| Read | Queries | 50 articles | 4,980 articles |
|---|---|---|---|
| Blog home (`/api/v1/blog/`) | 29 | 107 ms | 140 ms |
| List page 1 | 25 | 151 ms | 142 ms |
| Last list page (5 / 400) | 21 / 25 | 71 ms (2 cards) | 152 ms |
| List page 1, Hindi | 25 | 142 ms | 174 ms |
| Category list | 29 | 133 ms | 167 ms |
| Article | 53 / 51 | 186 ms | 234 ms |
| Feed (en) | 7 | 51 ms | 85 ms |

Before the key-first change (same volume, earlier stack): list page 1 164 ms, blog home 158 ms, article 273 ms.
The full list query sorted 5,030 wide rows (49 ms); it now sorts keys only (18 ms) and fetches the 12 rows shown.

## Constitution re-check (after implementation)

| Principle | Result |
|---|---|
| I. API-first | Lists, fallback, badges, related articles, cards, feeds, sitemap entries and block #37's cards come from the API (`blog.public`, `blog.api`); the web renders |
| II. Vertical slices | specify → clarify (owner answers: Writer role, en/hi/both, likes and comments, 018/018a split, draft until published, home row) → plan → tasks → analyze → implement (6 stories) → converge (no gaps) |
| III. Test-first | Public rules, languages, permissions, workflow, scheduling, volume and every payload covered by pytest; each story has E2E |
| IV. Bilingual, structured | An article may be English only, Hindi only or both (ADR-0016); new strings in en and hi; one React component per new block (#37) |
| V. Premium, accessible, fast | Kit and tokens only, one `ArticleCard`; axe clean; server components only (no new client code on public blog routes besides the existing engagement and share islands); three new Lighthouse legs |
| VI. Secure, private | Writers edit only their own articles and can't publish; comments and authors are allow-listed payloads (no emails, no linked accounts); `ShareEvent` stays anonymous |
| VII. Self-hosted | Cards drawn by the API (Devanagari through Raqm), feeds and sitemap served by us; no new third-party origin |
| VIII. Simplicity | Reused Wagtail workflow, engagement, search, sharing and sitemap; one public module; deviations recorded in the plan |
| IX. Automate | `seed_blog` (`--volume`, `--index`), `blog_timing`, `ui-shots` group `blog`, CI Lighthouse legs |

## Quickstart results per story

| Story | Result |
|---|---|
| US1 reader | ✅ `/blog` with featured article, category chips, popular tags, list pages, article with cover, byline, reading time, table of contents, related articles; en/hi |
| US2 Writer → Reviewer | ✅ Writer creates from a starter, submits to "Review before publishing"; Reviewer approves or asks for changes; scheduled go-live from beat; "Articles to review" on the dashboard |
| US3 en / hi / both | ✅ Lists show the reader's version or the other one with a language badge and notice; hreflang only for both |
| US4 browse and follow | ✅ category, tag and author pages with paging; RSS per language (latest 50) |
| US5 likes and comments | ✅ kind `article`; linked authors receive the comment email in their language |
| US6 across the site | ✅ search kind `article`, preview cards (`article`, `blog`), sitemap section `blog`, nav link (page chooser, hidden while draft), home "From the blog" row (block #37), share bar |

## Decisions and known issues

- **The blog starts as a draft** (owner): `seed_cms` / `setup_site` create both blog pages unpublished; the nav
  link, home row, feeds and sitemap section stay hidden until the Owner publishes them in `/cms-admin/`.
- **Lists sort keys, then fetch the page** (found at volume): sorting full article rows (body included) over 5,000
  articles cost 49 ms per list request; `blog.public.keys_of` + `cards_for` sort only keys and fetch the 12 rows
  shown, and one narrow query gives both the total and the page.
- **Seed text is real prose**: a repeated filler sentence embedded at 0.835 against gibberish (above
  `SEMANTIC_MIN` 0.83), so search answered nonsense; seed articles now use study sentences (0 results for nonsense).
- **Hindi blog title**: `ensure_blog_pages` saved the translated title only in the revision; it now sets it on the
  page (test added).
- **Cards made before 018 keep their URLs**: new card fields enter the version hash only when they differ from
  the default.
- **A draft needs only a title** (found by CI's E2E): the Authors panel's one empty row stayed required on a
  draft save, and the slug stayed empty when the title field never lost focus. The form now drops an empty author
  row on drafts (submitting still needs one) and fills an empty slug from an ASCII title (pytest added).
- **`/blog/page/1` is redirected by the proxy** (found by CI's mobile WebKit): the ISR page's
  `permanentRedirect()` reached browsers with two identical `Location` headers, which WebKit joins into
  `/blog,%20/blog`. Other routes that redirect from ISR pages (renamed lessons, paths) may send the same pair;
  WebKit isn't tested on them yet (follow-up).
- **Article script size is reported, not gated** (owner, 2026-12-05; see SC-001).
- Block #37 placed on an article can list that same article (the spec doesn't require excluding it).
- Volume pages are created through `add_child` (no revisions): a few minutes for 5,000.

## CI

- PR #16 run 47530223251 (`b71163f`, `full-ci`): API, Web, Contract and 13 of 14 Lighthouse legs passed. Failed:
  the new `article` leg on script size (161,204 B against 153,600 B; see SC-001) and E2E shard 1 on
  `blog-workflow` (a Writer's title-only draft was refused; the spec had only failed locally for the
  environmental `docker` reason, so it had never run). Fixed in `17fd703` (form + owner's `script_report` decision).
- Run 47538477139 (`17fd703`): 20 of 21 passed; E2E shard 2 failed on mobile WebKit only (`/blog/page/1` sent two
  `Location` headers). Fixed in `01eda60` (proxy redirect + unit test).
- Run 47542387970 (`01eda60`): **all 21 checks passed**: API 24 min, Web 1 min, Contract, E2E shards 1–3
  (14 / 12 / 7 min: desktop Chromium, Chrome H.264, mobile WebKit) and all 15 Lighthouse legs. The new `blog-en`
  and `blog-hi` legs pass every budget, including the 153,600 B script gate; `article` passes LCP, CLS and the
  scores and warns on script size (161,204 B), as decided.
- Locally, the `docker` stand-in (`docker` forwarded to the dev VM) made the staff specs runnable from the host;
  the 20 environmental failures in the local run were specs of that kind.
