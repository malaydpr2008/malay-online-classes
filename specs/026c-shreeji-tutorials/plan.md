# Implementation Plan: Vidya Setu becomes Shreeji Tutorials (Slice 026c)

**Branch**: `claude/dazzling-johnson-c1xb9k` (session branch; spec folder `026c-shreeji-tutorials`) | **Date**: 2026-12-13 |
**Spec**: [spec.md](spec.md) | **Decisions**: ADR-0020, ADR-0021, [research.md](research.md)

## Summary
Rename what people see from "Vidya Setu" to "Shreeji Tutorials" (Latin letters in both languages), move the service's web
addresses under `/institute/…` with one-hop permanent redirects from every old address, make the brand page `/institute`
the door (Register · I have a joining slip · My Shreeji Tutorials), mark Shreeji's own institute as the brand's centre (its
page is `/institute`, its form `/institute/register`), and make the names under `/institute` one namespace. Code names,
tables and API paths stay.

## Technical Context
**Language/Version**: Python 3.12 (Django 5.2, DRF, Wagtail 8.1); TypeScript strict (Next.js 16, next-intl)
**Primary Dependencies**: no new package
**Storage**: PostgreSQL: one column + one partial unique constraint on `setu.Institute` (data-model.md)
**Testing**: pytest (API), Vitest (web unit), Playwright (E2E, CI stack); GitHub CI decides
**Target Platform**: the existing site; production deploy as usual (quickstart § Go-live)
**Project Type**: web application (`apps/api` + `apps/web`)
**Performance Goals**: home JS ≤ 150 KB, LCP ≤ 2.0 s, CLS ≤ 0.1: unchanged (no client code added; research R10)
**Constraints**: ADR-0019 walls; business rules in the API; en+hi together; 360 px; one redirect hop
**Scale/Scope**: ~27 web routes moved, 12 message keys per language, ~10 server-built links, 2 bot texts groups

## Constitution Check
| Principle | How this slice keeps it |
|---|---|
| I · API-first, one backend | The centre, registration state and slug rules come from the API (`GET /setu/centre/`, `Refused("name_reserved")`); the web draws what it is told |
| II · Vertical slices via Spec Kit | Spec → clarify → plan → tasks; owner decisions in ADR-0020/0021 before any code |
| III · Test-first where it matters | Redirect table, address helpers, name guards and namespace rules get tests first (tasks mark them) |
| IV · Bilingual, structured | Every changed text in en and hi together; the name in Latin letters by the owner's choice; `just i18n-check` |
| V · Premium, accessible, fast | Door built from the kit, 360 px, axe; no client JS, no budget growth |
| VI · Secure and private | Same permissions and 404s at new addresses (`test_apart.py` unchanged); robots disallow the work area; the centre endpoint shows only slug, name and a yes/no |
| VII · Self-hosted ops | `setup_site` runs the name check and alerts; one-off owner mark via `hc-apps manage`; logged for the server agent |
| VIII · Simplicity | Proxy redirect like the existing ones; one helper per side; no shared build artifact; no code rename |
| IX · Automate repetition | Address helpers replace ~40 hand-written paths; guard tests catch the old name and old paths |

Result: **PASS**, no exceptions (Complexity Tracking empty). Re-checked after design: PASS.

## Project Structure

### Documentation (this feature)
```text
specs/026c-shreeji-tutorials/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md
├── contracts/addresses.md · contracts/api.md
├── checklists/requirements.md
└── tasks.md            # /speckit-tasks
```

### Source Code (what changes)
```text
apps/api/
├── setu/addresses.py                 # NEW: the address helpers + RESERVED + name_taken()
├── setu/models/institutes.py         # brand_centre field + constraint; Record actions
├── setu/migrations/0007_brand_centre.py
├── setu/services.py                  # slug choice/rename refuse reserved + page slugs; mark/clear centre
├── setu/api.py, notify.py, pdf.py, workspace_views.py   # links via addresses.py; centre switch on staff page
├── setu/api_pages.py (or api.py)     # GET /setu/centre/
├── setu/management/commands/setu_brand_centre.py, setu_check_names.py
├── setu/wagtail_hooks.py, templates/setu/*.html          # "Shreeji Tutorials" labels
├── setu/tests/test_addresses.py, test_old_name.py, test_names.py, test_centre.py
├── institute/paths.py                # NEW: child_slugs()
├── institute/models.py               # InstitutePage children: refuse reserved + institute slugs
├── telegram/texts.py                 # bot/email texts renamed (en, hi)
├── cms/paths.py                      # RESERVED_SLUGS kept; comment
├── core/management/commands/setup_site.py  # runs setu_check_names
└── core/public_reads.py              # centre endpoint in NOT_CONTENT
apps/web/
├── src/app/[locale]/(site)/institute/{work,apply,invite,join,my,for-institutes,register,[slug]}/…  # moved from setu/, vidya-setu/, institutes/
├── src/app/[locale]/(site)/[[...slug]]/page.tsx   # no /institute/* static params; door strip for page type institute
├── src/components/institute/InstituteDoor.tsx     # NEW server component
├── src/components/cms/…                           # shared CMS page loader for institute/[slug]
├── src/lib/setu-paths.ts                           # NEW: address helpers (`lib/setu.ts` exists, so not `lib/setu/`)
├── src/lib/setu-redirect.ts + src/proxy.ts         # NEW: old → new, 308, one hop
├── src/components/setu/*.tsx, shell/AccountMenu.tsx, shell/MenuSheet.tsx  # links to /institute/…, label key
├── src/app/robots.ts                               # private paths
├── messages/en.json, hi.json                       # renamed texts, institute.door namespace, errors.name_reserved
├── tests/unit/no-old-name.test.ts, setu-redirect.test.ts, setu-paths.test.ts
└── e2e/setu*.spec.ts (paths), e2e/institute-door.spec.ts (NEW)
docs/  05 (addresses), 11 (V-rows done), 08 (status), CLAUDE.md (setu section)
```

**Structure Decision**: existing web application layout; no new app or package.

## Delivery order (stories → tasks)
1. **US1 Name** (P1): texts, labels, guards. Small and independent; can ship first.
2. **US3 + US5 Addresses** (P1): `addresses.py`/`setu-paths.ts`, route move, proxy redirects, links, robots, E2E paths.
3. **US2 Door** (P1): centre flag, endpoint, `/institute/register`, the door strip.
4. **US4 Namespace** (P2): reserved names, both forms, `setu_check_names` in `setup_site`.
5. Docs and wrap-up (`/slice-wrapup`), with a coordination log entry for the go-live mark.

## Tests that prove the acceptance
| Acceptance | Test |
|---|---|
| No old name (SC-001) | `no-old-name.test.ts` (both message files), `test_old_name.py` (bot/email texts, templates, staff labels) |
| One-hop redirects, query and locale kept (SC-002) | `setu-redirect.test.ts` (every pattern × en/hi × query × trailing slash); E2E `institute-door.spec.ts` follows 5 old URLs and an old slip QR |
| Links use new addresses | `test_addresses.py` (each helper; notify/pdf/invite outputs); source test refusing `/setu/` and `/institutes/` literals outside the redirect table |
| Door (US2, SC-003) | E2E at 360 px, en and hi, signed out and in; Register hidden without a centre |
| Namespace (US4, SC-006) | `test_names.py` (apply, rename, page form, `setu_check_names` exit codes) |
| Nothing broke (US5, SC-004, SC-005) | `test_apart.py`, all 024–026a E2E from the new menu entries, axe on new routes |
| Budgets (SC-007) | CI Lighthouse legs and home JS budget, unchanged |

## Risks
- **Next route conflict** between the catch-all's static params and `institute/[slug]` (research R2): proven by `next build`
  in CI and E2E on `/institute/gallery` early in US3.
- **Old QR codes on paper**: covered by the redirect test and an E2E run of a slip made before the move.
- **Production collision** (an institute slug equal to a reserved word): reported by `setup_site`; precedence keeps the
  door working until renamed.

## Complexity Tracking
None.
