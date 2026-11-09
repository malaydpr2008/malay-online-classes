# Validation: Search & Recommendations (Slice 010)

## Spike (T006, 2026-11-09, dev PC)

### (a) Postgres: Hindi words, trigrams, extensions

Hub (`postgres`) and `compose.ci.yml` Postgres give identical results: PostgreSQL 17.11, collation and ctype
`en_US.utf8`, `pg_trgm` 1.6, `unaccent` 1.1, `vector` 0.8.7.

| Check | Result |
|---|---|
| `to_tsvector('simple', 'त्रिकोणमिति के नियम और समीकरण')` | `'त्रिकोणमिति':1 'के':2 'नियम':3 'और':4 'समीकरण':5` (whole words, vowel signs kept) |
| `show_trgm('त्रिकोणमिति')` | 12 trigrams (word not split) |
| `similarity('त्रिकोणमिति', 'त्रिकोणमित')` (Hindi typo) | 0.77 |
| `similarity('algebra', 'algbra')` | 0.50 |
| `to_tsvector('english', 'Python loops and functions')` | `'python' 'loop' 'function'` (stemmed) |

R3's risk does not materialise: Hindi typo tolerance works through the lexicon too. Short English words score near the
0.45 threshold (`pythn`/`python` ≈ 0.44), so the threshold is tuned in T026. Production's host PG17 must also use a UTF-8
ctype (noted in the coordination entry, T046).

### (b) Model cost (int8 ONNX, onnxruntime CPU, 2 intra-op threads)

| Measure | Value |
|---|---|
| Load | 0.75 s |
| Query embedding (100 short queries, warm) | p50 2.1 ms, p95 2.5 ms, max 3.0 ms |
| 32 passages of ~130 tokens | 0.70 s with the memory arena, 1.18 s without |
| Process RSS added | +400 MB loaded; peak +536 MB with the CPU memory arena, +407 MB without |

Decision: the memory arena and memory patterns are off (`embedder.OnnxBackend`); background batches are slower but each
process stays near +400 MB. R4's estimate (200–250 MB per process) was low: production (3 gunicorn workers + 2 worker
children) adds about **2 GB**, not 1.2 GB. Research R4 and the plan are corrected.

### (c) Cross-language similarity (query → passage cosine)

| Query | Related English passage | Unrelated passage |
|---|---|---|
| त्रिकोणमिति | 0.844 | 0.766 |
| पायथन में लूप कैसे लिखें | 0.880 | 0.789 |
| बीजगणित की मूल बातें | 0.855 | 0.771 |
| बिजली का नियम | 0.855 | 0.775 |
| bijli ka niyam (Hinglish) | 0.824 | 0.809 |

e5 scores cluster high: unrelated pairs reach ~0.79–0.81, so `SEMANTIC_MIN` must sit above 0.80 (starting at 0.82) and is
tuned in T026. Hinglish separates weakly, as the clarification expected.

### (d) R1: the `@modal` slot adds no JavaScript (T016)

Production build on the dev PC (`next build`, Windows chunking), against the CI stack's API. `scripts/script-sets.mjs`
listed the script URLs of `/`, `/hi`, `/courses`, a course, a lesson, `/answers`, `/donate` and `/about`, before and after
adding `app/[locale]/@modal/default.tsx`, a placeholder `@modal/(.)search/page.tsx`, `search/page.tsx` and the `modal` slot
in the locale layout: **all eight pages load byte-identical script sets** (same content-hashed files; home 189,350 B gzip
on Windows both times). Interception beside `[[...slug]]`, under `/hi` and focus return are proven by
`e2e/search-palette.spec.ts` (T021). R1 stands; the iframe fallback (R1b) is not needed.

Two follow-ups found while measuring the finished dialog:

- **Payload of a first open.** With the slot in the locale layout, opening the dialog fetched a 172 KB (34 KB on the
  wire) RSC payload: the whole document layout again, with its inlined CSS twice, fonts and the shell script. All page
  routes moved into a route group `app/[locale]/(site)/` whose trivial layout owns the slot; URLs are unchanged.
- **Shared icons.** The search results first used `BookOpen` and `MessageCircleQuestion`, which the mobile tab bar also
  uses (and the dialog used the menu's `X`). Turbopack then split those icons into shared modules inside the shell
  chunk: **+65 B gzip on every page** (diff of the shell chunk against a base build in a separate worktree). Search uses
  other icons and an inline close glyph; `search-guards.test.ts` fails if search ever imports an icon a shell client
  component uses. After both changes all eight pages are again byte-identical to the base (home 189,350 B on Windows).


## SC-005 · first open on a throttled phone (T021)

`e2e/search-palette.spec.ts`, Chromium with CPU ×4 and Lighthouse's Slow 4G (150 ms RTT, 1.6 Mbit/s), a fresh context
each time, click after the page's own prefetches finished; CI-like stack on the dev PC, 2 Playwright workers.

| Build | Click → field focused (3 runs) | Last key → results (3 runs) |
|---|---|---|
| Slot in the locale layout (172 KB payload) | 1071 / 839 / 1070 ms (median 1070: **fail**) | 538 / 548 / 434 ms |
| Slot in the `(site)` group | 1054 / 805 / 747 ms (median **805**) | 437 / 398 / 452 ms (median **437**) |

Both targets hold on the median (< 1 s; < 0.5 s plus the 150 ms typing pause).

## US2 · relevance on the judged set (T023, T026)

`manage.py search_eval` with the real model on the CI stack's seeded library (`seed_courses` + `seed_qa`), 2026-11-09.

| Category | First run | Final | Gate |
|---|---|---|---|
| english (11) | 11/11 | **100 %** | ≥ 90 % |
| hindi (12) | 8/12 (67 %) | **100 %** | ≥ 90 % |
| typo (11) | 10/11 | **100 %** | ≥ 90 % |
| question (10) | 9/10 | **90 %** | ≥ 90 % |
| hinglish (6, report only) | 4/6 | 67 % | — |
| similar: paraphrase suggested (11) | 10/11 | **91 %** | ≥ 80 % (SC-007) |
| similar: unrelated silent (10) | 10/10 | **100 %** | ≥ 90 % (SC-007) |

What changed between the runs:
- **Typos with swapped letters** ("pyhton": trigram similarity 0.27 to "python") were missed by trigram matching alone.
  Corrections now take trigram look-alikes (threshold 0.2) plus same-first-letter words of similar length, and keep those
  within a Damerau edit distance of 1 (≤ 5 letters), 2 (≤ 9) or 3. A prefix index on the lexicon serves the second lookup.
- **Hindi function words** (का, की, में…) made every Hindi row a word match. A short stop list removes them from a
  query unless nothing else is left.
- **Meaning cut-off.** e5 scores cluster high: nonsense ("qqxqqzz") reaches 0.816 against our library, true Hindi→English
  matches 0.86–0.87. A fixed `SEMANTIC_MIN` of 0.82 let noise in, and failed nothing reliably. Now meaning matches count
  only when the best one reaches **0.83**, and then only those within **0.03** of it (`engine.confident`).
- The judged set accepts any of seed_qa's three copies of a topic (demo-q08/q18/q28 are all the triangle question).

Misses left: "how do plants make their food" (the model ranks photosynthesis below 0.83), two Hinglish queries, and one
paraphrase ("Why does anything raised to the power of zero give one?").

Final settings: `TYPO_MIN_SIMILARITY` 0.2 (pre-filter), `SEMANTIC_MIN` 0.83, `SEMANTIC_MARGIN` 0.03, `SIMILAR_MIN` 0.86,
`RELATED_MIN` 0.82, `LESSON_QA_MIN` 0.87.

## US5 · lesson → Question similarity (T039)

Real model, seeded library: "What is a variable?" → "What does a variable mean in algebra?" 0.888 (right); "Like terms"
→ the same Question 0.859 (loose); "One-step equations" → "power zero" 0.854 (wrong); loops and hello-world lessons ≤ 0.83.
`LESSON_QA_MIN` = 0.87 keeps the right one and drops the others.

## SC-002 / SC-003 · speed at size (T024, T026)

`manage.py seed_search_volume` on the CI stack: 505 courses, 5,006 lessons, 1,030 Questions, each with an English and a
Hindi index row (13,084 rows, random normalised vectors for generated items). `scripts/search-load.py`: 400 requests of
`GET /api/v1/search/` (grouped preview, all four kinds), English, Hindi, typo and question-style queries with a varying
suffix so query embeddings are computed, timed at the client over loopback through Caddy (an upper bound of server time).
CI stack: 2 gunicorn workers.

| Build | Clients | p50 | p95 | max |
|---|---|---|---|---|
| First version (sync workers, 4 vector queries, uncached rows) | 1 | 161 ms | 215 ms | 269 ms |
| | 10 | 905 ms | **1,065 ms** | 1,401 ms |
| Final, meaning matching on | 1 | 82 ms | 121 ms | 166 ms |
| | 10 | 143 ms | **239 ms** | 309 ms |
| Final, meaning matching off (SC-003) | 1 | 55 ms | 78 ms | 132 ms |
| | 10 | 128 ms | **238 ms** | 316 ms |

What changed (profiled in the API container: ~28 queries per search, the public filter and row hydration dominant):
- gunicorn `gthread` workers with 4 threads (`config/gunicorn.py`): searches mostly wait on PostgreSQL, and threads share
  the process's one copy of the model, so memory doesn't grow.
- Result rows are cached per item and language for 5 minutes and forgotten whenever indexing touches the item.
- Meaning matches for all kinds come from one HNSW query instead of four.
- The lesson visibility check reads keys and paths only.

Both p95 values are under 300 ms with 10 searches at once (SC-002) and with meaning matching off (SC-003).

**Bug found while measuring:** the embedding worker, finding a row whose language version had gone (here the generator's
synthetic Hindi rows; in real use an unpublished Hindi translation), removed the **whole** item, English included.
It now re-indexes the item, which drops only the stale language (`test_a_vanished_translation_never_takes_the_english_rows_with_it`).
