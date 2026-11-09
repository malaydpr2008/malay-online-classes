# Research & Decisions: Search & Recommendations (Slice 010)

Each decision lists what was chosen, why, and what was rejected. R-numbers are referenced from the plan, tasks and code comments.

## R1 · How the search panel loads without touching the home JS budget

- **Decision:** a Next.js **intercepting route**. `app/[locale]/search/page.tsx` is the full results page (server-rendered, plain GET
  form, works without JavaScript). `app/[locale]/@modal/(.)search/page.tsx` renders the same search UI as a dialog over
  the current page when `/search` is reached by client navigation; `@modal/default.tsx` renders nothing. The header search
  control is a server-rendered `Link` (`prefetch={false}`) to `/search`. The shell script's new `search` handler only binds
  `/` and Ctrl/⌘+K to `link.click()`, so the keyboard path takes the same client navigation. The dialog's code is a route chunk,
  downloaded on first open, never on page load.
- **Spike gate (first task of US1):** prove (a) home, catalog, course, lesson and answers pages load **byte-identical script
  sets** to `main` with the slot added, (b) the interception works next to the optional catch-all `[[...slug]]` CMS route
  and under `/hi`, (c) closing (Escape, close button, browser Back) returns focus to the control. If any fails, use the
  fallback.
- **Fallback (R1b):** the video embed's precedent (slice 004): the shell script opens a full-screen `<iframe>` of an own document
  `/embed/search?locale=` (outside `[locale]`, skipped by the proxy) and listens for `postMessage` close/open-result events.
  It costs a whole document per first open, and its focus handling is weaker, so it is the fallback, not the choice.
- **As built (T016, validation.md § Spike d):** the slot lives in a route group `app/[locale]/(site)/` whose trivial
  layout renders `{children}{modal}` (all page routes moved there; URLs unchanged). In the locale layout, every first
  open re-sent the whole document layout (172 KB RSC). The slot's catch-all page is `@modal/[[...slug]]` (it must use
  the same parameter name as the CMS route) and renders nothing, so choosing a result closes the dialog. Search code must
  not import a lucide icon the shell's client components use (a shared icon cost +65 B on every page; guard test).
- **Rejected:** a client component in the header (any client code in the shell lands on every page; the CI home budget has ~40 B
  headroom). A plain-DOM palette inside the shell script (it would grow every page's HTML by several KB and duplicate
  the React results page; constitution exception (a) is for small enhancements).

## R2 · Index shape: one search document per item and language

- **Decision:** table `search_document`, one row per `(kind, key, locale)` where `kind ∈ {course, lesson, question, path}` and
  `key` is the content's `translation_key` (the same addressing as engagement targets and progress). It holds a weighted
  `tsvector` (A title, B subtitle/short description/question text, C body/written answer/subject and tag names,
  D transcript), the source object id, `course_key` for lessons and `embed_hash` (hash of the text the embedding is made from).
  A GIN index on the vector.
- **Rationale:** FR-001/FR-002/FR-005. Searching one table across four kinds is a single indexed query; grouping by key collapses
  language versions. Wagtail's own search backend indexes per model with no cross-kind weights or Hindi control, and the
  public filtering would still be ours.
- **Rejected:** Wagtail search (`wagtail.search` Postgres backend): no control over weights, typo terms or the public rule;
  Elasticsearch/Meilisearch/Typesense: a new service with RAM cost (constitution VII, VIII) for a library of thousands, not millions.

## R3 · Word matching and typo tolerance

- **Decision:** text search configuration per language: `english` for English rows (stemming: "loops" → "loop"), `simple` for
  Hindi (Postgres has no Hindi stemmer); both through `unaccent`. The query is parsed like slice 007's `_tsquery` (terms
  OR-ed per word, prefix match `:*` on the last word while typing). **Typos:** a lexicon table `search_term(word, locale)`
  with a GIN `gin_trgm_ops` index holds every distinct word in the index (upserted on indexing, pruned nightly). Each query
  word of 4+ characters that is not in the lexicon is expanded with up to 2 lexicon words with trigram similarity ≥ 0.45
  (setting). Rank = `ts_rank_cd` with weights {A 1.0, B 0.4, C 0.2, D 0.1}, so title matches beat body matches (US2 #4), and
  corrected words score 0.7× an exact word.
- **Rationale:** FR-002, FR-003, US2 #1. Correcting words against the lexicon gives typo tolerance in body text too, not
  just titles, and keeps the GIN tsvector index in use.
- **Risk to verify (spike task):** `pg_trgm` splits words with the database's character classification. Devanagari vowel signs
  (category Mc/Mn) may break trigrams under some collations. *(Spike: no problem on PG17 with `en_US.utf8`.)*
- **As built (T026):** trigram similarity alone misses swapped letters ("pyhton"/"python" 0.27). Candidates are trigram
  look-alikes (pre-filter 0.2) plus same-first-letter words of similar length (prefix index); a Damerau edit distance
  of 1 (≤ 5 letters), 2 (≤ 9) or 3 decides. Hindi function words (का, की, में…) are dropped from queries. Test on the hub DB and a fresh PG17 (`compose.ci.yml`). If
  Hindi trigrams are unreliable, Hindi typo tolerance relies on meaning matching (R4); this is recorded in `validation.md`, and
  the Hindi-typo queries in the judged set show the effect.
- **Rejected:** `similarity()` over whole titles (misses body typos, slow without the `%` operator's threshold), `fuzzystrmatch`
  Levenshtein (no index support).

## R4 · Meaning matching: model, runtime, where it runs

- **Decision:** `intfloat/multilingual-e5-small` (384 dims, roadmap choice), **int8-quantised ONNX** export, run with
  `onnxruntime` (CPU) and `tokenizers` in a small `search.embedder` module. Passages are embedded as `"passage: …"` and queries
  as `"query: …"` (the model's required prefixes), mean-pooled and L2-normalised. Model files are downloaded **at image build
  time** from a pinned Hugging Face revision with a SHA-256 check into `/opt/models/e5-small` (a `just search-model` recipe
  does the same for host-side runs). No content or query leaves our servers (FR-026).
  - **Passage embeddings** are computed by the existing Celery `worker` (default queue, task `search.embed_pending`, batches of 32).
  - **Query embeddings** are computed in the API process on demand, cached in Redis by normalised query (24 h), with a hard budget
    of 150 ms: on timeout or error the search is lexical only (FR-004). The model loads once per process (lazy, plus a warm-up in
    gunicorn's `post_worker_init`).
- **Cost (constitution VII), measured in the spike (`validation.md`):** about 135 MB on disk; about +400 MB RSS per process that
  has loaded it with onnxruntime's memory arena off (3 gunicorn workers + 2 Celery children in production ≈ 2 GB of the 32 GB).
  Query embedding of a short query: p95 2.5 ms on the dev PC. **No new service**, so the home-cloud service list is unchanged; the RAM
  increase and the build-time model download are announced in the coordination file (task in Polish).
- **Rejected:** PyTorch + sentence-transformers (about 2 GB of wheels, 500+ MB RSS per process); `fastembed` (does not ship this model);
  a dedicated embedding service (a new container to request and run, no benefit at this scale); an external embedding API
  (privacy, FR-026, and cost).

## R5 · Vector storage and search

- **Decision:** `pgvector` Python package (`VectorField`, `HnswIndex`), table `search_embedding(kind, key, locale, embedding vector(384),
  embed_hash, model, updated_at)` with an HNSW index on cosine distance (`m=16, ef_construction=64`). This is the `EMBEDDING` table
  of `docs/03-domain-model.md`, addressed by `(kind, key, locale)` instead of a generic content type (as engagement does).
- **Rationale:** the extension exists on the hub and on production PG17 (contract). About 13,000 rows at target size: HNSW answers in a few ms.

## R6 · Combining word and meaning results

- **Decision:** **Reciprocal Rank Fusion** (k = 60) of two ranked lists of keys: lexical (R3, top 50) and semantic (R4/R5, top 50 with
  cosine similarity ≥ `SEMANTIC_MIN` so unrelated items don't fill the list). An item in both lists ranks above items in one.
  Grouped preview: top 5 per kind; paged list: fused order within one kind. Catalog and `/answers` use the same function
  restricted to their kind and their filters; an explicit sort replaces relevance order (FR-015).
- **Rationale:** FR-003, US2 #3. RRF needs no score calibration between `ts_rank` and cosine and is the standard hybrid method.
- **As built (T026):** e5 scores cluster high (nonsense 0.816, true Hindi→English matches 0.86–0.87), so meaning
  matches count only when the best reaches `SEMANTIC_MIN` 0.83, and then those within `SEMANTIC_MARGIN` 0.03 of it.
- **Rejected:** a learned weighted sum (needs calibration data we don't have); semantic-only (bad for exact names like "c++").

## R7 · The public rule at read time

- **Decision:** candidates come from the index; then they pass through the existing public querysets (`public_courses()`,
  `public_lessons()` incl. `VISIBLE_LESSON`, `public_questions()`, live learning paths) with `pk__in`, before hydration. The index
  never decides visibility (FR-024). Signals also delete or refresh rows when content stops being public, but that is housekeeping.
- **Rationale:** a stale row can't leak anything, and the hydration step is where result rows get their title, context, path and
  thumbnail in the reader's language.

## R8 · Keeping the index fresh

- **Decision:** `search.indexing.index_item(kind, key)` rebuilds one item's rows in all locales synchronously in
  `transaction.on_commit` (word data immediately, FR-023), and marks the embedding pending when `embed_hash` changed.
  Triggers: Wagtail `page_published`, `page_unpublished`, `post_delete`, `page_moved` for course, chapter (re-indexes its lessons),
  lesson and question pages; LearningPath, Subject and Tag snippet saves (re-index affected items in a task); `ytsync` visibility
  changes (`youtube_available`, left playlist). `search.embed_pending` runs on enqueue and every 2 minutes from beat, so a down
  worker catches up on return (FR-027). `manage.py search_index --rebuild` upserts everything in batches without truncating,
  so search answers during a rebuild; `--status` prints indexed / pending / failed counts (FR-025). `--prune` removes rows of
  deleted content and stale lexicon words (nightly via beat).
- **Rejected:** a nightly full rebuild only (stale for a day); database triggers (Wagtail's page tree and revisions make them
  fragile).

## R9 · Catalog and answers: instant results without a client island

- **Decision:** the catalog's existing GET filter form gains a search field `q`. The shell script's `catalog` handler (already on
  that form) gains a debounced `input` listener (350 ms, ≥ 2 characters or empty): it fetches the same URL the form would load,
  swaps `#catalog-results` from the response's HTML and updates the address with `history.replaceState`, keeping focus and
  caret in the field. Enter and the Apply button keep the full-page GET. `/answers`' filter form gets the same handler. The
  server render with `?q=` is what a shared link shows.
- **Rationale:** US3, FR-014; no new JS on the catalog page (LCP and size unchanged without a query), and server markup stays the
  single source of the grid.
- **Rejected:** a client search island on the catalog (adds a route chunk to `/courses` and duplicates the server grid).

## R10 · Related content

- **Decision:** built from English (source) embeddings: course related = manual `RelatedCourse` first, then nearest public courses
  (cosine ≥ `RELATED_MIN`), up to 4. Question related = slice 007's topic rule first, then nearest public Questions. Lesson
  "Answers about this topic" = nearest public Questions to the lesson's passage embedding (cosine ≥ `LESSON_QA_MIN`), up to 3.
  Computed in the existing detail payloads, so they are cached in the ISR page (FR-022). A new embedding appears on the next
  rebuild of the page; we don't revalidate the `cms` tag after embedding (it would rebuild the whole site).

## R11 · Similar questions while typing

- **Decision:** `POST /api/v1/questions/similar/` with `{text, locale}` (a POST so the draft text is not in any URL or access log,
  FR-018). Embeds the text as a query, returns up to 5 public Questions with cosine ≥ `SIMILAR_MIN`; no lexical step. No logging of the
  body, no audit, not cached. Throttle `search_similar` 30/min. The `/answers/ask` form (route-local client, slice 007) calls it after
  3+ words, debounced 600 ms, and aborts stale requests.

## R12 · Privacy of search queries

- **Decision:** no query is stored by the application (clarification 3). The palette's recent searches live in `localStorage`
  (`moc-recent-searches`, at most 5, with a clear button). The Redis query-embedding cache key is a hash of the normalised query,
  with no user, session or IP. Access logs record request URLs as for every page; production log retention is the server agent's.
  `/search` is `noindex` and `Disallow`ed in robots.

## R13 · Measuring relevance and speed

- **Decision:** a judged query set `apps/api/search/eval/queries.yaml` (≥ 40 queries over the seeded library: English, Devanagari
  Hindi, typo, question-phrased, plus a reported-only Hinglish group). `manage.py search_eval` prints top-5 hit rate per category;
  `just search-eval` runs it. `scripts/search-load.py` / `just search-load` generates the SC-002 library
  (`manage.py seed_search_volume`: 500 courses, 5,000 lessons, 1,000 Questions × 2 languages, random-but-normalised vectors so
  generation takes seconds) and measures p50/p95 at the API with 1 and 10 concurrent clients. Results go in `validation.md`.
- **Tests without the model:** unit and API tests use a deterministic fake embedder (`SEARCH_EMBEDDER=fake`: hashed bag-of-words
  vectors, so paraphrases sharing words are "similar"). The real model runs in `search_eval`, the spike and one pytest marked
  `model` (skipped when the model files are absent). The CI API job runs `just search-model` first (it reuses the
  self-hosted runner's download cache, checksum-verified) so the marked test runs there; `just gate` does the same.
