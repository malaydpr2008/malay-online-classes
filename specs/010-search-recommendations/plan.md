# Implementation Plan: Search & Recommendations (Slice 010)

**Branch**: `010-search-recommendations` | **Date**: 2026-11-09 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/010-search-recommendations/spec.md`

## Summary

One hybrid search over public courses, lessons, Questions and learning paths: Postgres full-text search with per-language
configs, typo correction against a trigram lexicon, and meaning matching with multilingual-e5-small (int8 ONNX, run on our
own CPU), fused by Reciprocal Rank Fusion and filtered through the existing public rules at read time. It powers a global search
dialog (an intercepting route, so no JS on page load), a full `/search` page, search on `/courses` and `/answers`, similar
questions on `/answers/ask`, and similarity-filled related lists on course, Question and lesson pages. A new `search` app
holds the derived index, kept fresh by publish signals and a Celery embedding task on the existing worker.

## Technical Context

**Language/Version**: Python 3.13, TypeScript strict

**Primary Dependencies**: Django 5.2, DRF, drf-spectacular, Wagtail 8.1, Celery; Next.js 16, next-intl. **New (API):** `pgvector`
(Django field and HNSW index), `onnxruntime` (CPU), `tokenizers`. **New artefact:** int8 ONNX export of `intfloat/multilingual-e5-small`
(~120 MB), downloaded at image build from a pinned revision with a SHA-256 check (R4). **No new web dependencies.**

**Storage**: PostgreSQL (hub in dev, host PG17 in production) with `vector`, `pg_trgm`, `unaccent` already present: tables
`search_document`, `search_term`, `search_embedding` (data-model.md). Redis: query-embedding cache (DB 3), throttles.

**Testing**: pytest (fake embedder; one `model`-marked test with the real model), `manage.py search_eval` (judged set), `scripts/search-load.py`,
Vitest, Playwright + axe, Lighthouse CI

**Target Platform**: Docker on the Windows dev PC; home Ubuntu server later (slice 014)

**Project Type**: Web application (`apps/api`, `apps/web`, `packages/api-client`)

**Performance Goals**: p95 < 300 ms at the API for search over 500 courses / 5,000 lessons / 1,000 Questions × 2 languages, at 1 and 10
concurrent clients (SC-002); query embedding ≤ 150 ms budget, else lexical only (FR-004); first open of the dialog < 1 s on 4G (SC-005)

**Constraints**: home JS ≤ 153,600 B with ~40 B headroom; LCP ≤ 2.0 s; CLS ≤ 0.1; no client components in blocks or the shell; public
pages ISR; no new production service (home-cloud contract)

**Scale/Scope**: 6 user stories, 30 FRs, 1 new app, 3 tables, 2 new endpoints + 3 extended payloads + 2 extended list params,
3 management commands, 2 web routes (+1 intercepted), 1 shell-script handler (+ catalog handler extension)

## Constitution Check

*Gate: passed before Phase 0, re-checked after Phase 1 design.*

| Principle | How this slice complies | Status |
|---|---|---|
| I. API-first | Search, similar questions and related lists are endpoints or payload fields ([contract](contracts/search-api.md)) for web and the future app; ranking, thresholds, typo rules and the public rule are server-side. The shell script's new `search` handler makes no API call; the catalog handler fetches the page's own HTML, not the API (no new rule mirror) | ✅ |
| II. Vertical slices | Spec Kit flow; branch = spec folder; demoable with `just seed` + `just search-index --rebuild` | ✅ |
| III. Test-first | Indexing, public filtering, fusion, typo expansion, thresholds and throttles tested with the code; every story has API and E2E tests (below); relevance gated by the judged set | ✅ |
| IV. Bilingual, structured | Hindi rows and queries are first-class (per-language configs, cross-language meaning match); all new strings en + hi; no new blocks | ✅ |
| V. Premium, accessible, fast | Dialog follows the WAI-ARIA combobox pattern, axe on every new view; JS on page load unchanged (R1); catalog has no new chunk (R9); budgets below | ✅ |
| VI. Secure, private | No query stored (R12); similar-questions text is POSTed and never logged; results only pass the public rule (R7); throttles; `/search` noindex | ✅ |
| VII. Self-hosted | **No new service.** The model runs in existing `api` and `worker` processes: about +2 GB RSS in production (spike: +400 MB per process), justified in R4 and announced to the server agent (task T046) together with the build-time model download | ✅ (justified) |
| VIII. Simplicity | Postgres for everything (no search engine service); RRF instead of tuned weights; derived tables rebuildable by one command | ✅ (see Complexity Tracking) |
| IX. Automate | `just search-model`, `search-index`, `search-eval`, `search-load`; `/new-api-resource search …` for the endpoints | ✅ |

Post-design re-check: no new violations.

## Project Structure

### Documentation

```text
specs/010-search-recommendations/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md
├── contracts/search-api.md
├── checklists/requirements.md
└── validation.md          (at wrap-up)
```

### Source Code

```text
apps/api/
├── search/                       # NEW
│   ├── models.py                 # SearchDocument, SearchTerm, SearchEmbedding (R2, R3, R5)
│   ├── documents.py              # per-kind text extraction: weighted parts + passage text (R2)
│   ├── indexing.py               # index_item / remove_item / rebuild / prune (R8)
│   ├── embedder.py               # onnx | fake | off backends, query cache, time budget (R4, R13)
│   ├── lexical.py                # tsquery building + typo expansion (R3)
│   ├── semantic.py               # nearest(…) by query or by item (R5, R10)
│   ├── engine.py                 # search(q, locale, kinds, filters) → fused keys (R6) → public filter (R7)
│   ├── results.py                # hydration to SearchResult rows in the reader's language
│   ├── related.py                # related courses / questions / lesson answers (R10)
│   ├── signals.py · tasks.py     # publish hooks; embed_pending, prune (beat)
│   ├── serializers.py · views.py · urls.py · throttles.py
│   ├── management/commands/      # search_index, search_eval, seed_search_volume
│   ├── eval/queries.yaml         # judged set (R13)
│   └── tests/
├── courses/api.py · views.py     # catalog `q`; course `related` fill; lesson `related_questions`
├── qa/selectors.py · views.py    # `q` → engine; related fill; POST questions/similar/
├── config/settings/base.py       # SEARCH settings, throttles, beat entries
├── config/gunicorn.py            # NEW: post_worker_init warm-up
└── Dockerfile                    # model stage (pinned download + sha256)

apps/web/src/
├── app/[locale]/search/page.tsx                 # full results page (noindex)
├── app/[locale]/@modal/(.)search/page.tsx       # intercepted dialog (R1)
├── app/[locale]/@modal/default.tsx
├── app/[locale]/layout.tsx                      # renders the `modal` slot
├── components/search/                           # server: ResultList, ResultRow, server-labels.ts
├── components/search/client/                    # SearchDialog, SearchBox (combobox), recent searches
├── components/shell/Header.tsx                  # search Link (server markup, prefetch={false})
├── components/shell/enhance-script.ts           # `search` handler (/ and Ctrl/⌘+K); catalog handler: debounced swap (R9)
├── components/courses/CatalogBrowser.tsx        # `q` field
├── components/qa/client/…ask form               # similar questions (R11)
├── lesson page                                   # "Answers about this topic" (server)
└── lib/search/*                                  # browserApi wrappers for the dialog

scripts/search-load.py · justfile (search-model, search-index, search-eval, search-load) · .github/workflows (search-model step)
```

**Structure Decision**: a separate `search` app owns the index and ranking; `courses` and `qa` call it for their `q` and related lists,
so the public rule and card shapes stay in their apps. Web search UI is route-local (`components/search/client/*`), guarded by ESLint
and a Vitest import test like slices 006–009.

## Performance budgets

| Budget | How it holds |
|---|---|
| Home JS ≤ 150 KB | The header gets a server-rendered `Link` (the Link runtime is already in the shell); the dialog is a route chunk of the intercepted route (R1). Spike task proves byte-identical script sets on home, catalog, course, lesson and answers; CI decides |
| Shell script size | `search` handler ≈ 10 lines; catalog swap ≈ 20 lines (inline HTML, not JS budget). Size before/after in `validation.md` |
| Catalog / answers LCP ≤ 2.0 s | No new chunk; without `q` the render is unchanged; with `q` one extra indexed query. `lcp-compare` covers `/courses`, `/courses?q=…` and `/search?q=…` |
| Search p95 < 300 ms | One GIN-indexed lexical query, one HNSW query, one public-filter query per kind over ≤ 50 candidates; query embedding cached and budgeted; query count asserted in tests; measured by `just search-load` |
| Course / Question / lesson pages | Related lists are computed in the existing ISR payloads (one HNSW query each), no client code |
| Ask page | Similar-questions call is inside the existing route-local form bundle |

## en/hi strings

Namespace `search` (scoped to search routes via server labels, not added to `LocaleDocument`'s global namespaces). Additions to `courses`,
`qa` and `nav`. `just i18n-check` enforces both. Hindi is a first draft, reviewed with `/ui-review`.

| Key | English | Hindi |
|---|---|---|
| `nav.search` | Search | खोजें |
| `search.title` | Search | खोज |
| `search.label` / `search.placeholder` | Search courses, lessons and answers / Search… | कोर्स, पाठ और उत्तर खोजें / खोजें… |
| `search.shortcutHint` | Press / to search | खोजने के लिए / दबाएँ |
| `search.close` | Close search | खोज बंद करें |
| `search.groupCourses` / `groupLessons` / `groupAnswers` / `groupPaths` | Courses / Lessons / Answers / Learning paths | कोर्स / पाठ / उत्तर / लर्निंग पाथ |
| `search.seeAll` | See all results | सभी परिणाम देखें |
| `search.seeAllKind` | See all {count} | सभी {count} देखें |
| `search.resultsCount` | {count, plural, =0 {No results} one {# result} other {# results}} | {count, plural, =0 {कोई परिणाम नहीं} other {# परिणाम}} |
| `search.empty` | Nothing matches "{query}". | "{query}" से कुछ नहीं मिला। |
| `search.emptyHint` | Try other words, or browse: | दूसरे शब्द आज़माएँ, या देखें: |
| `search.browseCourses` / `browseAnswers` | All courses / All answers | सभी कोर्स / सभी उत्तर |
| `search.recent` / `clearRecent` | Recent searches / Clear | हाल की खोजें / साफ़ करें |
| `search.tooShort` | Type at least 2 letters. | कम से कम 2 अक्षर लिखें। |
| `search.error` | Search isn't available right now. Please try again. | खोज अभी उपलब्ध नहीं है। कृपया फिर कोशिश करें। |
| `search.lessonIn` | Lesson in {course} | {course} का पाठ |
| `search.kindFilter` / `kindAll` | Show / Everything | दिखाएँ / सब कुछ |
| `search.englishOnly` | In English | अंग्रेज़ी में |
| `courses.searchLabel` / `searchPlaceholder` | Search courses / Search courses… | कोर्स खोजें / कोर्स खोजें… |
| `courses.sortRelevance` | Best match | सबसे उपयुक्त |
| `qa.similarTitle` | Already answered — does one of these help? | पहले से उत्तर दिए गए — क्या इनमें से कोई मदद करता है? |
| `qa.lessonAnswers` | Answers about this topic | इस विषय पर उत्तर |

## API endpoints

See [contracts/search-api.md](contracts/search-api.md): `GET /search/` (grouped or paged), `POST /questions/similar/`; `q` on
`GET /courses/` and changed `q` on `GET /questions/`; `related` filling on course and Question detail, new `related_questions` on lesson
detail. Client regenerated (`just gen-client`) with no diff in CI.

## Tests that prove each acceptance criterion

| Criterion | Tests |
|---|---|
| **Roadmap: typo and Hindi queries return relevant results** / US2, SC-001 | `search/tests/test_lexical.py`: typo expansion (1–2 letters, ≥ 4 chars), no expansion for known words, Devanagari tokens, title > body rank, `c++`/`class 10` kept, punctuation-only → empty. `search/tests/test_engine.py`: fusion order (both lists > one), semantic off → lexical only, budget timeout → `semantic: false`, one item per key across locales, Hindi reader gets hi rows then en fallback. `search/tests/test_model.py` (`model` mark): real e5 cross-language pair (Hindi query ↔ English lesson). `manage.py search_eval` ≥ 90 % top-5 per gated category, result recorded |
| **Roadmap: < 300 ms p95** / SC-002, SC-003 | `just search-load` at 1 and 10 clients, with and without semantic; query-count assertions in `test_views.py`; numbers in `validation.md` |
| US1 global search / FR-008–FR-013, SC-005, SC-008 | `search/tests/test_views.py`: grouped and paged shapes, `kind` filter, paging, too-short 400, 200-char cut, throttle, no cookies. Vitest: `SearchBox` keyboard model (↑/↓/Enter/Escape), stale-response guard, recent searches cap 5 + clear + storage failure; import-guard test (only search routes import `components/search/client`). `e2e/search-palette.spec.ts`: click and `/` open, results, keyboard open, Escape returns focus, Back closes, `/hi` labels and hi paths, no search chunk before first open (request listener), no-JS `/search` form, mobile full-screen, axe (both themes, both languages) |
| US3 catalog and answers / FR-014–FR-016 | `courses/tests/test_catalog_search.py`: `q` + filters + facets, relevance default, explicit sort keeps matches. `qa/tests/test_list.py` updated for hybrid `q`. Vitest/E2E `e2e/catalog-search.spec.ts`: typing swaps results and keeps focus, address updated, reload/shared URL equal, Enter works without the handler |
| US4 similar questions / FR-017–FR-018, SC-007 | `qa/tests/test_similar.py`: ≥ 3 words, threshold, ≤ 5, public only, throttle, the text never reaches logs (caplog) or cache. `search_eval` similar-question set (paraphrases en/hi, unrelated). `e2e/qa-similar.spec.ts`: suggestion appears, opens in a new tab, sending still allowed |
| US5 related / FR-019–FR-022 | `search/tests/test_related.py`: manual first and in order, fill to 4, never self or duplicates, thresholds, unpublished excluded; Question topic rule first; lesson ≤ 3 and empty under threshold. Payload tests in `courses` and `qa`. E2E: course page related section, lesson "Answers about this topic" |
| US6 freshness / FR-023–FR-027, SC-006 | `search/tests/test_indexing.py`: publish/edit/unpublish/delete/move for each kind, chapter unpublish hides its lessons, YouTube-unavailable and left-playlist lessons hidden, Hindi translation indexed, subject rename re-indexes, pending marked on text change only, model change → all pending. `test_tasks.py`: embed batch, 3 failures → failed, beat sweep picks up missed rows. `test_commands.py`: `--rebuild` upserts without truncation, `--status` counts, `--prune`. R7 leak test: a row left for unpublished content never appears |
| FR-026 no outside service | `test_embedder.py`: ONNX backend loads only from `MODEL_DIR`; network disabled in tests (existing guard) |
| FR-028 strings | `just i18n-check` |
| FR-030 production | Coordination entry in home-cloud (RAM, model download) merged before slice wrap-up |
| SC-004 budgets | CI Lighthouse + home JS budget; `/search` added to Lighthouse CI; spike's byte-identical check; or `just lcp-compare` on the backup gate |

## Complexity Tracking

| Addition | Why needed | Simpler alternative rejected because |
|---|---|---|
| ONNX model in `api` and `worker` processes (+3 deps, ~2 GB RSS total) | Meaning match and Hindi↔English (US2, US4, US5) are in the roadmap's scope | Hosted embedding API sends content out (FR-026); PyTorch costs 2× RAM and GBs of wheels; a separate service adds a container to request and run |
| Intercepting + parallel route (`@modal`) | The only way to get a dialog over any page with zero JS on page load (R1) | A shell client component breaks the home budget; a plain-DOM palette bloats every page's HTML |
| Catalog handler HTML swap (shell script) | "Instant results" on the catalog without a client island (R9) | A client island adds a route chunk to `/courses` and duplicates the server grid |
| Typo lexicon table | Typo tolerance in body text with index support (R3) | Title-only trigram misses most typos; Levenshtein has no index |

## Production impact (home-cloud coordination)

No new service. To announce in `docs/07-coordination.md` (Log + our Contract rows) by PR in `home-cloud`: the API image now downloads a
pinned model (~120 MB) from huggingface.co at build time (the deploy gate needs that host reachable), and `api` + `worker` use about
2 GB more RAM. The beat schedule gains two entries. No new variables are required (`SEARCH_*` have defaults).

## CI cost

No new workflows. The API job gains a cached `just search-model` step. Three or four new E2E spec files run in the slice's single `full-ci` run on
`dev-pc`. If CI can't run, the backup gate applies (constitution 1.2.0).
