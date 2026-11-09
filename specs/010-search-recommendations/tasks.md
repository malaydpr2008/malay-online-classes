# Tasks: Search & Recommendations (Slice 010)

**Input**: `specs/010-search-recommendations/` (spec, plan, research, data-model, contracts, quickstart)

**Tests**: required by constitution III and the plan's acceptance table. Domain tests are written before or alongside the code.

**Format**: `- [ ] Tnnn [P] [USx] description with path`. `[P]` means it can run in parallel (different files, no unfinished dependency).

## Phase 1: Setup

- [X] T001 Add `pgvector`, `onnxruntime`, `tokenizers` to `apps/api/pyproject.toml` (`uv lock`); create the `search` app (`apps/api/search/`, `tests/`, `conftest.py` with `SEARCH_EMBEDDER=fake` and cache clearing) and register it, the `SEARCH` settings dict (every name and default in `data-model.md` § Settings) an env override `SEARCH_EMBEDDER` → `SEARCH['EMBEDDER']`, and throttle scopes `search` 120/min, `search_similar` 30/min in `apps/api/config/settings/base.py`; routes in `apps/api/config/urls.py`
- [X] T002 [P] Add `scripts/search-model.sh` + `just search-model`: download the int8 ONNX `multilingual-e5-small` model and tokenizer from a **pinned Hugging Face revision**, verify SHA-256 of each file, place them in `MODEL_DIR` (default `/opt/models/e5-small`; host runs use `.cache/models/e5-small`), skip when the hashes already match (R4)
- [X] T003 [P] Add a `model` stage to `apps/api/Dockerfile` that runs the same pinned download + checksum and copies the files into the dev, prod and worker targets; `just dev-up` rebuild; add a cached `just search-model` step to the CI API job in `.github/workflows/`
- [X] T004 [P] Extend the ESLint `no-restricted-imports` group in `apps/web/eslint.config.mjs` so `src/blocks/**` and `src/components/shell/**` can't import `@/components/search/client/*` or `@/lib/search/*`; add the import-guard Vitest `apps/web/tests/unit/search-guards.test.ts` (only `app/[locale]/search/**` and `app/[locale]/@modal/**` import them)
- [X] T005 [P] Add all en/hi strings from the plan's table to `apps/web/messages/en.json` and `hi.json` (`search`, plus `nav.search`, `courses.searchLabel/searchPlaceholder/sortRelevance`, `qa.similarTitle/lessonAnswers`); create `apps/web/src/components/search/server-labels.ts` on the `engagement` pattern; `just i18n-check`

## Phase 2: Foundational (blocks all stories)

- [X] T006 Spike (record in `specs/010-search-recommendations/validation.md` § Spike): (a) on the hub DB and on `compose.ci.yml`'s PG17, check `show_trgm()` / `similarity()` on Devanagari words with vowel signs and `to_tsvector('simple', …)` tokens (R3 risk); (b) load the ONNX model, time 100 short queries and a batch of 32 passages on this PC, record RSS (R4); (c) cosine of 5 Hindi↔English pairs. Adjust R3/R4 if a result contradicts them
- [X] T007 Implement `SearchDocument`, `SearchTerm`, `SearchEmbedding` in `apps/api/search/models.py` exactly as `data-model.md`: `kind` varchar(16) in {course, lesson, question, path}; `locale` varchar(5) in {en, hi}; unique `(kind, key, locale)`; GIN on `vector`; `SearchTerm` PK `(word, locale)`, `word` varchar(64), GIN `gin_trgm_ops`; `embedding` `vector(384)`, HNSW `vector_cosine_ops` (`m=16, ef_construction=64`); `embed_hash` char(64); `model` varchar(64); migrations (no `CREATE EXTENSION`: the hub provides them)
- [X] T008 [P] Write `apps/api/search/tests/test_embedder.py` and implement `apps/api/search/embedder.py`: backends `onnx` (loads only from `MODEL_DIR`, `"query: "`/`"passage: "` prefixes, mean pooling, L2 norm, lazy per-process singleton), `fake` (deterministic hashed bag-of-words, normalised), `off`; `embed_query(text)` with Redis cache keyed by SHA-256 of the normalised query (24 h) and the `QUERY_EMBED_BUDGET_MS` budget returning `None` on timeout/error; `embed_passages(texts)`; a `model`-marked test in `test_model.py` (skipped without model files): a Hindi query is nearer to its English lesson text than to an unrelated one
- [X] T009 [P] Write `apps/api/search/tests/test_documents.py` and implement `apps/api/search/documents.py`: for each kind and locale, the weighted parts (A title; B subtitle/short description/question text, path description; C body text, written answer, subject and tag names; D transcript; paths only title and description) and the passage text (title, summary, subject, tags, body up to 400 tokens) + `embed_hash`; rich text and StreamField flattened to plain text; lessons carry `course_key`
- [X] T010 Write `apps/api/search/tests/test_indexing.py` (core cases) and implement `apps/api/search/indexing.py`: `index_item(kind, key)` upserts all locale rows of public content and deletes the rest, builds the tsvector with `english`/`simple` through `unaccent`, upserts lexicon words, resets `embed_attempts` and leaves the embedding pending when `embed_hash` changed; `remove_item`; `rebuild(kind=None)` in batches without truncation; `embed_pending(limit)` computes pending embeddings in batches of 32 (increments `embed_attempts` on failure, ≥ 3 = failed) so the real model can be used before the Celery wiring of US6
- [X] T011 [P] Write `apps/api/search/tests/test_lexical.py` and implement `apps/api/search/lexical.py`: query normalisation (trim, 200-char cut, punctuation-only → empty, keep `c++`, `class 10`), per-word OR tsquery with prefix on the last word, typo expansion (words ≥ 4 chars not in the lexicon → up to 2 lexicon words with similarity ≥ `TYPO_MIN_SIMILARITY`, weighted 0.7), rank with weights {A 1.0, B 0.4, C 0.2, D 0.1}; returns ranked keys per kind (top 50)
- [X] T012 [P] Write `apps/api/search/tests/test_semantic.py` and implement `apps/api/search/semantic.py`: `nearest_to_vector(vector, kinds, locale_pref, min_sim, limit)` and `nearest_to_item(kind, key, kinds, …)` over English (source) embeddings unless asked otherwise, one row per key
- [X] T013 Write `apps/api/search/tests/test_engine.py` and implement `apps/api/search/engine.py` + `results.py`: `search(q, locale, kinds, restrict=None)` → RRF (k = 60) of lexical and semantic lists (R6) → public filter through `public_courses()`, `public_lessons()` (incl. `VISIBLE_LESSON`), `public_questions()`, live learning paths (R7) → one result per key, Hindi rows preferred for a Hindi reader with `fallback` for English-only → hydrated `SearchResult` rows (contract fields); `semantic: false` when the query vector is `None`; a stale row for unpublished content never returned (leak test)
- [X] T014 Add `apps/api/search/management/commands/search_index.py` (`--rebuild`, `--embed`, `--status`, `--prune`, `--kind`) and `just search-index`; test in `apps/api/search/tests/test_commands.py`

**Checkpoint**: `just search-index --rebuild` indexes the seeded library; engine tests pass with the fake embedder. Run `just verify --fast`.

## Phase 3: User Story 1 - Global search from any page (P1) 🎯 MVP

**Goal**: search dialog on every page, full `/search` page. **Independent test**: open by click and `/`, keyboard-only, no-JS, `/hi`, no chunk before first open.

- [X] T015 [US1] Use `/new-api-resource search SearchResult` (serializer, view, URL and test scaffolding only: there is no model) to add `GET /api/v1/search/` per `contracts/search-api.md` (grouped preview without `kind`, paged with `kind`/`page`, `query_too_short` 400, throttle `search`, no cookies) in `apps/api/search/{serializers,views,urls}.py`; tests in `apps/api/search/tests/test_views.py` incl. a query-count assertion; `just gen-client`
- [X] T016 [US1] Spike R1 in the web app: add `apps/web/src/app/[locale]/@modal/default.tsx` (renders `null`), a placeholder `@modal/(.)search/page.tsx`, render `modal` in `apps/web/src/app/[locale]/layout.tsx`; build and compare script sets of home, `/courses`, a course, a lesson, `/answers` against `main` (must be byte-identical); check interception beside `[[...slug]]` and under `/hi`. Record in `validation.md`; if it fails, switch to R1b (`/embed/search` iframe) and amend tasks T018–T020 accordingly
- [X] T017 [P] [US1] Create `apps/web/src/lib/search/api.ts` (generated-client wrapper over `@/lib/api`: `search(q, locale, kind?, page?)` with `AbortSignal`) and `apps/web/src/lib/search/recent.ts` (`moc-recent-searches`, max 5, clear, try/catch around storage) with Vitest tests
- [X] T018 [US1] Build `apps/web/src/components/search/client/SearchBox.tsx` (WAI-ARIA combobox + listbox, grouped options, ↑/↓/Enter/Escape, live region with the result count, 150 ms debounce, aborts stale requests, recent searches when empty, empty and error states with browse links) and `SearchDialog.tsx` (modal dialog, focus trap, full-screen below `md`, close via Escape/button/backdrop → `router.back()`, focus returned to the header control); Vitest for the keyboard model and stale-response guard
- [X] T019 [US1] Build `apps/web/src/app/[locale]/search/page.tsx` (dynamic, `noindex`, `pageMetadata()`, GET form that works without JS, server-rendered grouped results or a paged `kind` list with the kind filter and paging, `SearchBox` enhancing the field) and `apps/web/src/components/search/{ResultList,ResultRow}.tsx` (server, type icon, thumbnail with fixed size, context line, locale-prefixed `Link prefetch={false}`); add `/search` to robots `Disallow`
- [X] T020 [US1] Finish `apps/web/src/app/[locale]/@modal/(.)search/page.tsx` rendering `SearchDialog` with server labels; add the header control to `apps/web/src/components/shell/Header.tsx` (server `Link` to `/search`, `prefetch={false}`, icon + visually hidden label, `data-enhance="search"`, visible on all sizes, keeping the mobile tab bar unchanged); add the `search` handler to `apps/web/src/components/shell/enhance-script.ts` (`/` outside editable elements and Ctrl/⌘+K → `link.click()`; update the header comment) and its unit test
- [X] T021 [US1] Write `apps/web/e2e/search-palette.spec.ts`: click and `/` open with focus in the field, grouped results for a seeded query, keyboard-only open of a result, Escape returns focus, Back closes, `/hi` labels and Hindi paths, no search chunk requested before the first open, `/search` without JavaScript, mobile viewport full-screen, axe in both themes and languages; SC-005: under CPU ×4 and Slow-4G throttling, time from the click to a focused input < 1 s and to results after typing < 0.5 s after the pause, recorded in `validation.md`

**Checkpoint**: US1 demoable. Run `just verify` (has E2E). Commit `feat: global search dialog and results page (010 US1)`.

## Phase 4: User Story 2 - Typos and Hindi still find the right thing (P1) 🎯 Acceptance

**Goal**: relevance and speed proven. **Independent test**: `just search-eval` and `just search-load` meet SC-001/SC-002.

- [ ] T022 [P] [US2] Write `apps/api/search/eval/queries.yaml` (≥ 40 judged queries over the seeded library in categories `english`, `hindi`, `typo`, `question`, plus report-only `hinglish`; each with the expected `kind` + slug); extend `seed_courses`/`seed_qa` content only where a category lacks targets (seeds stay idempotent)
- [ ] T023 [US2] Add `apps/api/search/management/commands/search_eval.py` + `just search-eval`: runs the set through `engine.search` with the real model, prints top-5 hit rate per category and misses (`--verbose`), exits non-zero when a gated category is < 90 %
- [ ] T024 [P] [US2] Add `apps/api/search/management/commands/seed_search_volume.py` (500 courses, 5,000 lessons, 1,000 Questions × en/hi; random normalised vectors; refused unless `DEBUG` or `SEARCH_ALLOW_VOLUME`) and `scripts/search-load.py` + `just search-load` (realistic query mix incl. typos and Hindi, p50/p95 at 1 and 10 concurrent clients, with and without semantic)
- [X] T025 [US2] Add `apps/api/config/gunicorn.py` (`post_worker_init` warms the embedder) and use it in the Dockerfile `CMD` and `compose.ci.yml`
- [ ] T026 [US2] Tune `SEARCH` thresholds and weights against `search_eval`, then run `just search-load`; record the final values, per-category scores (Hinglish reported) and p50/p95 in `validation.md`. Any p95 ≥ 300 ms or a gated category < 90 % blocks the story

**Checkpoint**: acceptance criterion measured. Commit `feat: relevance tuning and load check (010 US2)`.

## Phase 5: User Story 3 - Search inside the catalog and the answers list (P1)

**Goal**: `q` on `/courses` and `/answers`. **Independent test**: typo + filter + sort, shared address reproduces the view.

- [X] T027 [P] [US3] Write `apps/api/courses/tests/test_catalog_search.py` and add `q` to `GET /api/v1/courses/` in `apps/api/courses/{api,views}.py` via `engine.search(…, kinds=["course"], restrict=<filtered queryset>)`: matches only, relevance order when `sort` is absent or `recommended`, other sorts keep the matches, facet counts reflect the query; `just gen-client`
- [X] T028 [P] [US3] Switch `q` in `apps/api/qa/selectors.py` (`list_payload`) from `search_ranks` to the engine, keeping chips, "Most liked" and paging; update `apps/api/qa/tests/test_list.py`; remove `search_ranks`/`_tsquery` if unused
- [X] T029 [US3] Add the `q` field (label, placeholder, `type="search"`) to `apps/web/src/components/courses/CatalogBrowser.tsx` and a "Best match" sort option shown only with `q`; pass `q` through the catalog page's API call and `hasCatalogFilters`
- [X] T030 [US3] Extend the shell script's `catalog` handler in `apps/web/src/components/shell/enhance-script.ts`: debounced `input` on `[name=q]` (350 ms, ≥ 2 chars or empty) fetches the form's URL, swaps `#catalog-results` from the response HTML, `history.replaceState`, keeps focus and caret, ignores stale responses; enable it on the `/answers` filter form (`apps/web/src/components/qa/QuestionFilters.tsx`); unit test for the swap
- [ ] T031 [US3] Write `apps/web/e2e/catalog-search.spec.ts`: typing `pythn` narrows the grid with focus kept, address updated, reload and a new context show the same view, subject filter + sort combine, `/answers` Hindi query, Enter works, axe

**Checkpoint**: Commit `feat: catalog and answers search (010 US3)`.

## Phase 6: User Story 6 - New and changed content becomes findable on its own (P1)

**Goal**: automatic freshness. **Independent test**: publish → found; unpublish → gone; worker down → catches up.

- [X] T032 [US6] Implement `apps/api/search/signals.py`: on `page_published`, `page_unpublished`, `post_delete`, `page_moved` for `CoursePage`, `ChapterPage` (its lessons), `LessonPage`, `QuestionPage`, and saves of `LearningPath`, `Subject`, `Tag`, call `index_item`/`remove_item` in `transaction.on_commit` (snippet changes re-index affected items through a task); hook `ytsync` visibility changes (`youtube_available`, left playlist) in `apps/api/ytsync/writer.py` via the same function; extend `test_indexing.py` for every trigger incl. Hindi translation publish
- [ ] T033 [US6] Implement `apps/api/search/tasks.py`: the Celery task `embed_pending` (calls `indexing.embed_pending` on the default queue), enqueued on index changes, plus beat entries every 2 minutes and nightly `prune` in `apps/api/config/settings/base.py`; `apps/api/search/tests/test_tasks.py` (batching, failure counting, model change → all pending, a sweep picks up rows missed while the worker was down)
- [ ] T034 [US6] Write the API-level test `apps/api/search/tests/test_freshness.py` (no admin UI in E2E): publish a lesson → found by word at once; run `embed_pending` → found by meaning; unpublish → gone

**Checkpoint**: Commit `feat: index on publish and background embeddings (010 US6)`.

## Phase 7: User Story 4 - Similar answered questions while typing (P2)

**Goal**: fewer duplicate suggestions. **Independent test**: a paraphrase of `demo-q01` is suggested; an unrelated question is not.

- [ ] T035 [US4] Write `apps/api/qa/tests/test_similar.py` and add `POST /api/v1/questions/similar/` in `apps/api/qa/{serializers,views,urls}.py` per the contract: `text` ≤ 1,000 chars and ≥ 3 words, `SIMILAR_MIN`, ≤ 5 QuestionCards, public only, throttle `search_similar`, the text never logged (caplog) or cached; `just gen-client`
- [ ] T036 [US4] Add a similar-question set (≥ 10 paraphrases en/hi, ≥ 10 unrelated) to `apps/api/search/eval/queries.yaml` and report it in `search_eval` (SC-007: ≥ 80 % found, ≥ 90 % unrelated silent)
- [ ] T037 [US4] Add similar questions to the `/answers/ask` form in `apps/web/src/components/qa/client/` (after 3 words, 600 ms debounce, aborts stale requests, list under the field with `qa.similarTitle`, links `target="_blank" rel="noopener"`, `aria-live="polite"`, nothing shown when empty; sending unchanged)
- [ ] T038 [US4] Write `apps/web/e2e/qa-similar.spec.ts`: signed-in Learner types a paraphrase → suggestion appears and opens in a new tab, unrelated text → none, sending still works, axe

**Checkpoint**: Commit `feat: similar questions while asking (010 US4)`.

## Phase 8: User Story 5 - Related content that keeps learners going (P2)

**Goal**: similarity-filled related lists. **Independent test**: course with one manual related course shows 4; lesson shows matching answers.

- [ ] T039 [US5] Write `apps/api/search/tests/test_related.py` and implement `apps/api/search/related.py`: `related_courses(course, language)` (manual `RelatedCourse` first in order, then `nearest_to_item` ≥ `RELATED_MIN`, up to 4, never self or duplicates, public only), `related_questions(question, language, topic_first)` (slice 007's rule first, then similar), `lesson_questions(lesson, language)` (≤ 3, ≥ `LESSON_QA_MIN`)
- [ ] T040 [US5] Use them in `apps/api/courses/api.py` (course and masterclass `related`; new lesson `related_questions` field) and `apps/api/qa/selectors.py` (`related`); payload tests in `apps/api/courses/tests/` and `apps/api/qa/tests/`; `just gen-client`
- [ ] T041 [US5] Render "Answers about this topic" on the lesson page (server component listing up to 3 Question links with `qa.lessonAnswers`, nothing when empty) next to the existing lesson sections in `apps/web/src/app/[locale]/courses/[course]/[lesson]/`; the course and Question pages need no change beyond the data
- [ ] T042 [US5] Extend an existing course/lesson E2E (or add `apps/web/e2e/related.spec.ts`): related courses count and manual-first order, lesson answers list present for a seeded lesson

**Checkpoint**: Commit `feat: similarity-filled related content (010 US5)`.

## Phase 9: Polish & cross-cutting

- [ ] T043 [P] Add `/search?q=algebra` to Lighthouse CI (`apps/web/lighthouserc.json`) and `just lcp-compare` (plus `/courses?q=python`); record the shell script size before/after in `validation.md`
- [ ] T044 [P] Update docs: `docs/03-domain-model.md` (EMBEDDING as built, addressed by kind/key/locale), `docs/02-course-structure.md` §§ 4, 7, 8 "As built (slice 010)", `docs/05-information-architecture.md` (search control and `/search`), `docs/09-ops.md` (model download, RAM, `search-index` commands), ADR `docs/adr/0014-hybrid-search-in-postgres.md` (R2–R6)
- [ ] T045 [P] Add a "Search (slice 010)" section to `CLAUDE.md` (the `search` app, `engine.search` as the only search entry, public rule at read time, fake embedder in tests, `just search-model/search-index/search-eval/search-load`, the `@modal` slot rule)
- [ ] T046 Open a PR in `malaydpr2008/home-cloud` that edits only our rows of `docs/07-coordination.md` and appends to its Log: no new service; API image downloads a pinned ~120 MB model from huggingface.co at build; `api` + `worker` use about 2 GB more RAM (spike: +400 MB per process); two new beat entries; `just gate` runs `just search-model`
- [ ] T047 Run `/ui-review /search` and the dialog over home and a lesson (en/hi, light/dark, mobile); fix findings
- [ ] T048 Run `/slice-wrapup` (converge, `just verify`, `validation.md`, roadmap ✅, PR with `full-ci`, merge on green)

## Dependencies

- Setup (T001–T005) → Foundational (T006–T014) → stories.
- US1 (T015–T021) first: it adds the search endpoint every UI uses. US2 (T022–T026) needs the endpoint and real content; US3, US6, US4, US5 depend only on Foundational (+ T015 for the client) and can follow in any order. The order above is by priority.
- T016 (R1 spike) gates T018–T020. T006 (DB/model spike) gates the thresholds in T011/T026.
- T046 must be merged (or at least opened and acknowledged) before wrap-up (FR-030).

## Parallel opportunities

- Setup: T002, T003, T004, T005 together after T001.
- Foundational: T008, T009, T011, T012 in parallel after T007; T013 after them.
- US2: T022 and T024 in parallel. US3: T027 and T028 in parallel. Polish: T043, T044, T045 in parallel.

## Implementation strategy

MVP = Setup + Foundational + US1 + US2: a working, measured global search that meets the roadmap acceptance. Then US3 and US6 (the
remaining P1s), then US4 and US5. After each story: `just verify --fast` (`just verify` when it has E2E), commit `feat: … (010 USx)`, continue.
