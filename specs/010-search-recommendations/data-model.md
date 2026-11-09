# Data Model: Search & Recommendations (Slice 010)

New app `apps/api/search/`. All tables are derived data: they can be dropped and rebuilt with `manage.py search_index --rebuild`.
No personal data is stored. Nothing here is edited in an admin.

## SearchDocument (`search_document`) — word index (research R2, R3)

| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| kind | varchar(16) | `course` · `lesson` · `question` · `path` |
| key | uuid | the content's `translation_key`, shared by language versions |
| locale | varchar(5) | `en` · `hi` |
| object_id | int | id of the page (course/lesson/question) or snippet (path) for this locale |
| course_key | uuid null | lessons only: their course's key (context line, grouping) |
| vector | tsvector | weighted A–D (R2), config `english` for `en`, `simple` for `hi`, through `unaccent` |
| embed_hash | char(64) | SHA-256 of the passage text the embedding is made from |
| embed_attempts | smallint | failed embedding attempts since the last change; ≥ 3 counts as *failed* in `--status` |
| updated_at | timestamptz | |

- Unique `(kind, key, locale)`. GIN index on `vector`. B-tree on `(kind, locale)`.
- Written only by `search.indexing` (R8). A row exists only for content that was public when indexed; reads re-check the public rule (R7).

## SearchTerm (`search_term`) — typo lexicon (R3)

| Field | Type | Notes |
|---|---|---|
| word | varchar(64) | lower-cased, unaccented lexeme as it appears in text |
| locale | varchar(5) | |

- Unique `(word, locale)` (an id PK). GIN `gin_trgm_ops` index on `word`, plus a `varchar_pattern_ops` index for
  same-first-letter candidates (swapped letters). Upserted on indexing (`ON CONFLICT DO NOTHING`), pruned nightly of words no
  `SearchDocument` contains.

## SearchEmbedding (`search_embedding`) — meaning index (R4, R5); the `EMBEDDING` table of `docs/03-domain-model.md`

| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| kind, key, locale | as above | unique together; same identity as the document |
| embedding | vector(384) | L2-normalised passage embedding |
| embed_hash | char(64) | the document's `embed_hash` it was computed from |
| model | varchar(64) | model id + revision; a change of model makes every row pending |
| updated_at | timestamptz | |

- HNSW index, `vector_cosine_ops`. **Pending** = a document whose `embed_hash` or the configured model differs from its embedding (or
  that has none). Passage text: title, subtitle/short description or question text, subject and tags, then body text up to 400 tokens.
- Deviation from `docs/03-domain-model.md` (`content_type, object_id`): addressed by `(kind, key, locale)` like engagement targets, so a
  rename, move or translation never orphans it. That doc is updated.

## Derived, not stored

- **Index status** (`search_index --status`): documents per kind/locale, embeddings up to date, pending, failed.
- **Search result** (API payload): kind, key, title, context, path, thumbnail, `fallback` (see contract).

## Settings (`SEARCH` in `config/settings/base.py`; tuned with `search_eval`, final values in `validation.md`)

| Name | Default | Meaning |
|---|---|---|
| `EMBEDDER` | `onnx` (`fake` in tests) | R13 |
| `MODEL_DIR` | `/opt/models/e5-small` | |
| `QUERY_EMBED_BUDGET_MS` | 150 | beyond it the search is lexical only (FR-004) |
| `TYPO_MIN_SIMILARITY` | 0.2 | trigram pre-filter; the edit distance decides (R3) |
| `SEMANTIC_MIN` · `SEMANTIC_MARGIN` | 0.83 · 0.03 | meaning matches only when the best reaches 0.83, then within 0.03 of it |
| `RELATED_MIN` · `LESSON_QA_MIN` · `SIMILAR_MIN` | 0.82 · 0.87 · 0.86 | cosine cut-offs, measured (validation.md) |
| `ON_COMMIT` | true (false in tests) | index after commit; tests run at once |
| `PREVIEW_PER_KIND` · `PAGE_SIZE` | 5 · 20 | |
| `MAX_QUERY_CHARS` | 200 | |

## Changes to existing models

None. `RelatedCourse` (manual related courses) and slice 007's related-questions rule are kept and come first (R10).
