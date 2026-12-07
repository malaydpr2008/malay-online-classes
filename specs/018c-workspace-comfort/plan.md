# Implementation Plan: Workspace comfort (Slice 018c)

**Branch**: `018c-workspace-comfort` | **Date**: 2026-12-07 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/018c-workspace-comfort/spec.md`

## Summary

Four staff-workspace comforts, all inside `/cms-admin/`, none changing a rule or the public website:
"Start from" templates on new standard pages (`cms/starters.py`, the article pattern of slice 018); search on every
snippet list plus filters on Announcements and Saved blocks (`search_backend_name = None`, a guard test over every
registered list); a **Hindi to update** attention kind and list derived from Wagtail's log (people's English
publishes vs the Hindi's last publish or "Up to date" mark, itself a log action: no new table); and dashboard quick
actions from a small registry each app fills with its own permission check. Decisions: [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 (Django 5.2, Wagtail 8.1, wagtail-localize). No TypeScript change.

**Primary Dependencies**: existing only: Wagtail `SnippetViewSet` (`search_fields`, `list_filter`,
`filterset_class`), `PagePermissionPolicy`, log action registry (`register_log_actions`), `construct_homepage_panels`.

**Storage**: PostgreSQL; no new table. One data migration grants `workspace.update_hindi` to Admin and Content
Editor. Marks are `PageLogEntry` / `ModelLogEntry` rows (action `workspace.hindi_up_to_date`).

**Testing**: pytest (templates validate and render in en/hi; list search guard and per-list search; announcement
filter; Hindi to update rule, permission, sync exclusion, mark, saved blocks, query count; quick actions per role).
One Playwright admin spec (create an About page from the template; dashboard quick actions as Admin and Writer).

**Target Platform**: the home server (production VM) and the dev VM.

**Project Type**: web application; only `apps/api` changes.

**Performance Goals**: dashboard and Hindi to update list < 1 s with 2,000 translated pages, 200 behind (SC-004);
the attention count is one query per item kind (pages, saved blocks) and is read once per request (015 registry).
Public budgets unchanged (no web change).

**Constraints**: no rule changes (FR-018); staff screens English; template placeholders en/hi; the workspace keeps
storing no rows of its own (015 data-model).

**Scale/Scope**: 4 templates, ~15 snippet lists, 1 attention kind, 1 report page + 1 POST action, 6 quick actions.

## Constitution Check

*GATE: passed before Phase 0; re-checked after Phase 1.*

| Principle | How this slice complies |
|---|---|
| I. API-First, One Backend | All rules in Django (`workspace.hindi`, `quick_actions`, `cms.starters`). No public API or OpenAPI change (`just gen-client` produces no diff, checked in validation). |
| II. Vertical Slices via Spec Kit | Spec → clarify (3 owner answers) → plan → tasks; stories shippable alone; branch = spec folder. |
| III. Test-First Where It Matters | Permission-bearing parts (quick actions per role, Hindi list refusal and mark) tested before wiring; guard test for list search; template validation test. |
| IV. Content Is Bilingual and Structured | Template placeholders in en and hi (test checks both); Hindi to update exists to keep the two languages in step. |
| V. Premium, Accessible, Fast | Admin only: Wagtail's own accessible components (buttons, listing, filters); public budgets untouched. |
| VI. Secure and Private by Default | Quick actions hidden by the same checks as their forms, forms still refuse; Hindi list and mark need `workspace.update_hindi` + edit permission on the item; mark is a CSRF POST recorded in Wagtail's log (who, when) on the Hindi item. |
| VII. Self-Hosted, Reproducible Operations | One data migration (grants), applied by the normal deploy; nothing for `setup_site`. |
| VIII. Simplicity and Boring Technology | No new table, no index rebuild, no dependency: Wagtail's log, filters and ORM search. |
| IX. Automate Repetition | Guard tests catch a future list without search and a template block outside the page set. |

**Post-design re-check:** no violations; nothing for Complexity Tracking.

## en/hi strings

- **Staff screens:** English only (labels: "Start from", template names, "Hindi to update", "Up to date",
  "Marked up to date with English", quick action labels). No `messages/*.json` change.
- **Template placeholders:** `cms/starters.py` `TEXTS["en"]` and `TEXTS["hi"]`, same keys (test). Hindi written in
  the same register as `blog/starters.py`.

## API endpoints

- **Public API / OpenAPI:** unchanged.
- **Admin (server-rendered, `/cms-admin/`):** see [contracts/admin.md](contracts/admin.md):
  `GET reports/hindi/`, `POST reports/hindi/<kind>/<id>/up-to-date/`; snippet list query params `q`, `when`,
  `level`, `purpose`, `locale`.

## Tests that prove each acceptance criterion

| Acceptance | Test |
|---|---|
| A new About page starts from its template (US1-1..4) | `cms/tests/test_starters.py`: each template × en/hi passes `PageBodyBlock().clean`; every block type is in `PageBodyBlock.child_blocks`; en/hi keys equal. `cms/tests/test_standard_page_form.py`: create with `start_from=about` fills the body in the parent's language; existing blocks kept; edit form has no field. |
| Templates render published unchanged (US1-5) | `cms/tests/test_starters.py::test_published_template_renders`: publish each, `GET /api/v1/cms/pages/...` 200 in en and hi. E2E `e2e/admin-workspace-comfort.spec.ts`: create About from template, preview shows its hero. |
| Every snippet list finds an item by name (US2-1, 4) | `workspace/tests/test_list_search.py`: every registered snippet viewset has `search_fields` (explained allow-list); per list, create an item, `GET list?q=<part>` shows it and not a control item; Devanagari name found. |
| Announcement and Saved block filters (US2-2, 3) | `cms/tests/test_snippet_filters.py`: now / scheduled / ended at a frozen time; purpose filter. |
| Publishing English puts Hindi on the dashboard until updated (US3-1..3, 6) | `workspace/tests/test_hindi.py`: person publishes English → counted and listed; Hindi publish → gone; Hindi draft save → still listed; mark → gone; English published again → back; no Hindi version / Hindi-only article → nothing; English unpublished → gone. |
| Saved blocks (US3-4) | same file: Saved block publish by a person → listed with snippet edit URL. |
| YouTube sync excluded (US3-5) | same file: `ytsync` fixture run changing a title → count unchanged. |
| Writers and Reviewers refused (US3-7) | same file: kind not in `attention.counts`, list 403/redirect, POST refused; Content Editor sees only pages they may edit. |
| Dashboard speed (SC-004) | `workspace/tests/test_hindi.py::test_query_count` (`django_assert_max_num_queries`); timings by `just workspace-load` after `seed_workspace --hindi 2000` (recorded in validation). |
| A role sees only the quick actions it may use (US4, SC-005) | `workspace/tests/test_quick_actions.py`: per role (Super Admin, Admin, Content Editor, Reviewer, Writer, Instructor) the shown set equals the expected set; every shown URL answers 200 for that user; a missing blog/courses index hides its action. |
| Budgets unchanged (SC-006) | CI Lighthouse + JS budget on `main` (no web diff); `just gen-client` no diff. |

## Performance budgets

No file under `apps/web` changes, so home JS, LCP and CLS are untouched by construction; CI measures them anyway.
Admin side: the attention count adds two queries per dashboard load (pages, saved blocks), cached per request by the
015 registry; the list paginates at 50.

## Project Structure

### Documentation (this feature)

```text
specs/018c-workspace-comfort/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md
├── contracts/admin.md
├── checklists/requirements.md
└── tasks.md (next step) · validation.md (at wrap-up)
```

### Source Code (repository root)

```text
apps/api/
├── cms/
│   ├── starters.py                 # new: four templates, en/hi placeholders (R1, R2)
│   ├── models.py                   # StandardPageForm (start_from), StandardPage.base_form_class
│   ├── wagtail_hooks.py            # search/filters on its snippets (R3, R4); quick action New page (R7)
│   └── tests/test_starters.py, test_standard_page_form.py, test_snippet_filters.py
├── courses/wagtail_hooks.py        # search on Subject, Tag, Instructor, Learning path; New course action
├── blog/wagtail_hooks.py           # New article actions (reuse NewArticleItem's check)
├── videos/wagtail_hooks.py         # Upload video / Add YouTube video actions
├── institute/, engagement/, qa/, donations/ wagtail_hooks.py   # search where missing
├── workspace/
│   ├── hindi.py                    # new: the rule, queryset, count, mark (R5)
│   ├── quick_actions.py            # new: registry (R7)
│   ├── panels.py                   # QuickActionsPanel
│   ├── views.py                    # HindiToUpdateView, mark POST (R6)
│   ├── wagtail_hooks.py            # attention kind, log action, URLs, Reports item, panel order
│   ├── models.py + migrations/0003_update_hindi.py   # permission + grants
│   ├── templates/workspace/hindi.html, panels/quick_actions.html
│   ├── management/commands/seed_workspace.py   # --hindi N (volume for SC-004)
│   └── tests/test_list_search.py, test_hindi.py, test_quick_actions.py
apps/web/e2e/admin-workspace-comfort.spec.ts   # admin flows (host, against the CI stack)
docs/05-information-architecture.md, docs/06-cms-blocks.md, docs/04-roles-permissions.md, CLAUDE.md
```

**Structure Decision**: the existing web application layout; each app registers its own quick actions and list
search, the workspace owns the registries and the Hindi rule (as with attention kinds in 015).

## Delivery order (stories)

1. **US2 List search** (P1, smallest, guard first).
2. **US1 Page templates** (P1).
3. **US3 Hindi to update** (P2).
4. **US4 Quick actions** (P2).
Then docs (05 § Staff workspace marks 018c built, 06 § Page templates, 04 new permission), CLAUDE.md section,
`/slice-wrapup`.

## Risks

- **wagtail-localize translation editor vs `pages:edit`:** for synced translations the edit URL opens the
  translation editor; for hand-made Hindi pages the normal editor. Both are the right place; E2E covers one.
- **Log completeness:** pages published before this slice have publish log entries from Wagtail (people) or none
  (seeds): on first deploy, the list shows only real person-made English changes newer than the Hindi, which is the
  intended reading. Validated on the CI seed.
- **Content Editor page permissions** may be scoped to subtrees; the list uses Wagtail's own policy, so it follows
  whatever the grants say.

## Complexity Tracking

None.
