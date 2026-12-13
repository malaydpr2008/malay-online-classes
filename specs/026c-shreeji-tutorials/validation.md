# Validation Record: Shreeji Tutorials (Slice 026c)

## Summary: success criteria (2026-12-13)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 old name gone | 0 visible "Vidya Setu" / "विद्या सेतु" | `no-old-name.test.ts` (both message files and all of `src/`) and `test_old_name.py` (bot texts, emails, staff menu, app and settings names, every `.py`/`.html`/`.txt` outside history): pass. Comments may say "formerly Vidya Setu" | ✅ |
| SC-002 old addresses | One redirect, both languages, query kept; old slips connect | `setu-redirect.test.ts`: 15 patterns × (English, Hindi, trailing slash) = 45 cases plus 8 addresses left alone. `institute-door.spec.ts` asks the running stack for six old addresses: 308, query kept. Slip QR `/setu/join/{code}` → `/institute/join/{code}` is one of them | ✅ unit · E2E on CI |
| SC-003 taps | Attendance ≤ 3 taps from home; the slip ≤ 2 from `/institute` | 026a walk in `setu.spec.ts` now starts from the renamed menu item; `institute-door.spec.ts` reaches the slip page in one tap at 360 px, en and hi | E2E on CI |
| SC-004 institutes apart | 0 leaks | `test_apart.py`, `test_source.py`: API paths unchanged, pass untouched | ✅ |
| SC-005 walks of 024–026a | All pass from the new entries | `setu.spec.ts` (addresses, menu entry, the centre switch and its form) | E2E on CI |
| SC-006 names | 0 collisions; each attempt refused | `test_names.py`: new institutes skip reserved words and page names; a page under the brand page refuses service words and institute addresses (the gallery keeps `gallery`); the old top-level words stay refused; `setu_check_names` lists each kind and fails. `setup_site` runs it last | ✅ |
| SC-007 budgets | Home unchanged | The door is server markup on `/institute` only; no client component or shell change (the menu label key only). Measured by CI's Lighthouse leg | CI |

## CI

PR #55 with `full-ci`, GitHub-hosted runners.

| Commit | CI result |
|---|---|
| `8c3428d` | API failed: Ruff E501, two comment lines over 100. Contract failed: a description shortened after the client was generated. The rest were cancelled |
| `054aca3` (lines wrapped, client regenerated) | **All green** ([run 49123510744](https://github.com/malaydpr2008/malay-online-classes/actions/runs/49123510744)): API, Web, Contract, E2E 3/3 and all 18 Lighthouse legs, `institute` included (SC-007) |

SC-002, SC-003 and SC-005 are therefore ✅ on CI (`institute-door.spec.ts`, `setu.spec.ts`). `ui-a11y.spec.ts` (axe on
every route, en/hi × light/dark) passed with the new routes. Merged 2026-12-13 as `2a76491`.

**Owed:** the owner's look at `/institute` and `/institute/work` on a phone (T048: `just ui-shots` needs the CI stack,
which this container lacks), and marking Shreeji Tutorials' own centre after deploy (`docs/09-ops.md`).

**Test totals (this container):** web Vitest 903 pass; API: see § Local runs. E2E and Lighthouse run on CI (no Docker here).

## Local runs

- Web: `tsc`, ESLint, Prettier, Vitest (903), `next build` (routes `/[locale]/institute/…` listed, no conflict with the
  CMS catch-all: `generateStaticParams` leaves `/institute/{one}` to its own route).
- API: Ruff, Ruff format, mypy (777 files), pytest for `setu`, `institute`, `cms/tests/test_models.py`, `workspace`,
  `telegram`, `core/tests/test_no_lost_content.py`.
- The joining slip's reference pictures (`setu/tests/pictures/slip-{en,hi}.png`) were kept anew after a look: the
  address on the slip is now `/institute/join`, and the letterhead line of slice 026 (street address) had not been
  taken into the old pictures.
- Not decisive here: `test_no_lost_content.py` cases that reach semantic search fail in this container because its
  pgvector is older than the project's (`hnsw.iterative_scan` unknown). Unrelated to this slice; CI decides.

## Known issues and decisions

- **`lib/setu-paths.ts`**, not `lib/setu/paths.ts`: `lib/setu.ts` already exists. Components write `/institute/…`
  literals; the guard in `setu-paths.test.ts` refuses old ones anywhere but the redirect table.
- **No `name_reserved` answer:** slugs are chosen by the service (a reserved word or a page name gets `-2`), and a
  rename keeps the address, so nothing can be refused for a name. Contract updated.
- **The centre read is cached with the `cms` tag**, like the page that draws the door; marking, clearing, pausing or
  opening the centre schedules the website's revalidation. The proxy's old-address table looks the centre up with a
  one-minute cache (only for `/institutes/{slug}`).
- **`/institute/{slug}` renders on demand** (it was ISR inside the catch-all for the gallery). The gallery is not a
  Lighthouse page; its CMS read stays cached by tag.
- **Go-live step:** the owner marks Shreeji Tutorials' own centre once (staff page or `setu_brand_centre <slug>`); until
  then the door shows no Register entry (`docs/09-ops.md`).
