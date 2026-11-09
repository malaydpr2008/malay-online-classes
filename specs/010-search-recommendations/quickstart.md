# Quickstart: Search & Recommendations (Slice 010)

## Setup
```bash
just dev-restart            # after switching to the slice branch
just search-model           # downloads the pinned int8 e5-small model (checksum-verified) into the model dir
just dev-up                 # new Python dependencies (pgvector, onnxruntime, tokenizers)
just migrate
just seed && just seed-qa   # seeded library (courses, lessons, 30 Questions)
just search-index --rebuild # word index at once; embeddings follow from the worker
just search-index --status  # expect 0 pending after a minute or two
```

## Prove each story
| Story | Check | Expected |
|---|---|---|
| US1 palette | Home → click the search icon, then press `/` on a lesson page; type `algebra`; ↓ + Enter | dialog opens with focus in the field, grouped results, result opens; Escape returns focus to the icon. Network tab: no search chunk before the first open |
| US1 no-JS | Disable JavaScript, click the icon | `/search` form page; submitting shows results |
| US2 typo / Hindi | `just search-eval` | per-category top-5 hit rate ≥ 90 % (Hinglish reported only) |
| US2 speed | `just search-load` | p95 < 300 ms at 1 and 10 concurrent clients on the SC-002 library |
| US2 fallback | `SEARCH_EMBEDDER=off` in the API env, restart, search | results still return (`"semantic": false`) |
| US3 catalog | `/courses`, type `pythn`, pick a subject; copy the address into a new window | grid narrows while typing, same view after reload |
| US4 similar | Sign in, `/answers/ask`, type a paraphrase of `demo-q01` | it appears under the field, opens in a new tab |
| US5 related | A course with one manual related course; a lesson whose topic has a Question | 4 related courses (manual first); "Answers about this topic" listed |
| US6 freshness | Publish a lesson in `/cms-admin/`; search its title at once and a paraphrase after 2 minutes; unpublish | found, found, gone |

## Gates
`just verify` (API/web tests, E2E, axe) · `just lcp-compare` (home, catalog, `/search`) · `just i18n-check`.
