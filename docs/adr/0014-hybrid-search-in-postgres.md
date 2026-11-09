# ADR-0014 · Hybrid search in PostgreSQL with a small local embedding model
- **Status:** Accepted · 2026-11-09 (slice 010).

## Context
Learners type in English and Hindi, often on phones, often with typos, and sometimes in Hindi for content that exists
only in English. Search has to answer in under 300 ms (p95) on one i7-4770K server, and the home page has about 40 B of
JavaScript budget left. Nothing a learner types may leave our servers.

## Decision
- **One derived index in PostgreSQL** (`apps/api/search/`): a weighted `tsvector` per item and language (`english`
  config for English, `simple` for Hindi), a trigram-indexed lexicon for typo correction (edit distance decides), and a
  `vector(384)` embedding per item and language with an HNSW index (pgvector).
- **Meaning matching** with `multilingual-e5-small`, int8 ONNX, run by onnxruntime inside the existing `api` and
  `worker` processes. The model is downloaded at image build from a pinned revision and checked by SHA-256.
- **Fusion**: Reciprocal Rank Fusion of the word list and the meaning list. Meaning matches count only when the best
  reaches 0.83 and then within 0.03 of it: e5 scores cluster high, so a fixed cut-off can't separate nonsense from a match.
- **Visibility is never the index's job**: candidates pass the existing public rules at read time.
- **The dialog** is an intercepted `/search` route in an `app/[locale]/(site)` route group: no page ships its code, and
  opening it fetches a small payload. `/search` itself works without JavaScript.

## Consequences
- No new service and no external call. About +400 MB RSS per process that loads the model (≈ 2 GB in production).
- Indexing follows publish signals; a missed signal leaves a stale row that can't leak anything, and a 2-minute sweep
  plus `search_index --rebuild` repair the rest.
- Relevance is measured, not assumed: `manage.py search_eval` runs a judged query set with per-category gates.
- Rejected: Elasticsearch/Meilisearch/Typesense (a new service for thousands of items), Wagtail's search backend (no
  cross-kind weighting, no typo lexicon, no control of the public rule), PyTorch (2× the memory), hosted embeddings
  (privacy).
