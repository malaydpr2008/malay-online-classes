# Validation Record: Workspace comfort (Slice 018c)

## Summary: success criteria (2026-12-07)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 About page from its template | every section in place in under 1 minute | E2E `admin-workspace-comfort.spec.ts` (Admin picks Start from = About, saves, every section present, timed < 60 s); request level: `cms/tests/test_standard_page_form.py` (en and hi text, empty choice, existing blocks kept, no choice when editing or on legal pages), `cms/tests/test_starters.py` (full validation and a published render in both languages) | ✅ (E2E on the PR's `full-ci` run) |
| SC-002 every list searches | 100 % of snippet lists find an item by part of its name | `workspace/tests/test_list_search.py`: guard over every registered snippet list (Footer is the one explained exception: one per language); 10 lists searched through their list page (part of the name, case-insensitive, control item absent); Hindi name found; `cms/tests/test_snippet_filters.py` Announcements now / scheduled / ended and level | ✅ |
| SC-003 Hindi to update follows publishing | listed at the next load, gone after a Hindi publish or Up to date | `workspace/tests/test_hindi.py`: a person's English publish lists the Hindi; a Hindi publish or Up to date clears it (until English changes again); a Hindi draft doesn't; automatic publishes, pages without Hindi and unpublished English never count; Saved blocks listed; roles, refusals, 404 for an item not on the list. `ytsync/tests/test_hindi_to_update.py`: a YouTube title change is not listed | ✅ |
| SC-004 dashboard speed | < 1 s with 2,000 translated pages, 200 behind; one query per item kind | dev VM, `just seed-workspace --hindi 2000` (4,000 pages, 200 waiting) + `just workspace-load`: count **110 ms**, full list **250 ms**. Queries fixed per item kind (`test_queries_do_not_grow_with_the_list`); dashboard warm ceiling 50 (`test_workspace_pages.py`) | ✅ |
| SC-005 quick actions per role | shown set = forms the role may open | `workspace/tests/test_quick_actions.py`: each role sees exactly the actions whose form it may open (and each shown link opens, 200); a missing section hides its action; a draft blog keeps New article. E2E: Admin sees all, Writer only the article actions | ✅ |
| SC-006 budgets | home JS, LCP, CLS unchanged | `git diff main` touches no file under `apps/web/src` or `packages/`; `just gen-client` leaves no diff; CI Lighthouse on the PR's `full-ci` run and on `main` | ✅ |

## Budgets

No `apps/web` source change is planned (only an admin E2E spec), so the public budgets are measured by CI on the
PR's `full-ci` run and on `main` only; no side-by-side home JS comparison is needed.

## Tests

- `just verify --fast` (dev VM, 2026-12-07, every story's code): API **2,047 passed**, 10 skipped (pytest, 74 min);
  web **57 files, 788 tests passed** (Vitest); ruff, mypy, ESLint, Prettier, i18n, gate parity, contract. The
  volume seed changed afterwards (ruff, format and mypy clean on it).
- New suites: `cms/tests/test_starters.py`, `test_standard_page_form.py`, `test_snippet_filters.py`;
  `workspace/tests/test_list_search.py`, `test_hindi.py`, `test_quick_actions.py`;
  `ytsync/tests/test_hindi_to_update.py`; E2E `admin-workspace-comfort.spec.ts` (runs on GitHub: the dev VM has no
  browsers and the host has no Docker for `grant_role`).

## Constitution re-check (after implementation)

| Principle | Result |
|---|---|
| I. API-first | No API or OpenAPI change (`just gen-client` no diff); the rules live in the backend (`workspace.hindi`, each app's quick-action check) |
| II. Vertical slices | specify → clarify (3 owner answers) → plan → tasks → analyze → implement (4 stories, one commit each) → converge (no gaps) |
| III. Test-first | Each story has request-level tests; guards fail on a list without search and on a template that doesn't validate |
| IV. Bilingual, structured | Template texts in en and hi; Hindi to update follows translation links, never translates |
| V. Premium, accessible, fast | Wagtail's own components (buttons, table, empty state); the public site is untouched; the Hindi list answers in 250 ms with 4,000 pages |
| VI. Secure, private | One permission (`workspace.update_hindi`) for the list and the mark; marking an item not on your list is 404; quick actions copy the forms' own checks and change no access |
| VII. Self-hosted | No new service, dependency or origin |
| VIII. Simplicity | No new table: the rule reads Wagtail's log and the mark is a log action; a registry like `attention` |
| IX. Automate | Migration grants the permission; `seed_workspace --hindi N` and `just workspace-load` time it |

## Quickstart results per story

Checked at request level on the dev VM (the tests drive the real admin views with the test client) and in the
browser by the E2E on GitHub; no manual click-through in the dev VM's admin.

| Story | Result |
|---|---|
| US1 Templates | ✅ About under the English home fills every section; Hindi home gives Hindi text; publishes and renders |
| US2 List search | ✅ every list searches (guard); Tags, Announcements (now / scheduled / ended, level) and Hindi names found |
| US3 Hindi to update | ✅ a person's English publish lists the Hindi with a dashboard count; Hindi publish or Up to date clears it |
| US4 Quick actions | ✅ Admin sees all six, Writer the two article actions; each shown link opens |

## Decisions taken while building

- Dashboard query ceiling (`test_the_dashboard_stays_within_its_query_ceiling`, warm): 45 → 50. The slice adds a
  fixed few queries per dashboard load, never per row: the Hindi to update count (pages, saved blocks) and the quick
  actions finding their sections (English home, courses section, the two blogs). Measured 49 with the test's data.
- "Up to date" is recorded only in Wagtail's log (page history, site history report), not also in `AuthEvent`
  (research R5).
- The browser spec checks that the Hindi to update list opens; the rule (person publishes, Hindi publish clears, Up to
  date, YouTube sync excluded, Saved blocks, roles) is covered by `workspace/tests/test_hindi.py` and
  `ytsync/tests/test_hindi_to_update.py`, including the list's HTTP flow. Making a person-published English change in
  the shared CI stack from the browser would publish over pages other specs read.

- Saved blocks: `purpose` is free text, so it is searched rather than filtered (research R4).
- Partner institute: one record per language; its list searches (guard), but the two-item search test can't create a
  second record in the same language.
- **Volume seed publishes as a person without a role** (`seed_workspace --hindi`): Wagtail's
  `skip_permission_checks=True`, so the log records a person's publish (what the rule counts) while
  the seed's account stays powerless. A run cut short is redone page by page.
