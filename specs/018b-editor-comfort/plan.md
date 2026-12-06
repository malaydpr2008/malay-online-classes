# Implementation Plan: Editor comfort (Slice 018b)

**Branch**: `018b-editor-comfort` | **Date**: 2026-12-06 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/018b-editor-comfort/spec.md`

## Summary

Staff reach the admin from the site: an "Admin workspace" item in the avatar menu and a floating "Edit this page"
pill, both added by the inline shell script from the session (which now says `can_admin`) and a per-page yes/no
check, so no JavaScript is added to any page. Every block in Wagtail's picker gets a one-sentence description and a
real screenshot taken from `/dev/blocks`; every page type gets a description. Saving a new author, category, tag,
subject, instructor, learning path or testimonial creates its copy in the other language, and every deploy backfills
missing copies. Hindi titles and names get readable English-letter slugs on their own. Decisions: [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 (Django 5.2, Wagtail 8.1, DRF), TypeScript (Next.js 16, App Router)

**Primary Dependencies**: existing only: Wagtail (`TitleFieldPanel`, `SlugInput`, block `is_previewable`/
`get_description`, `page_description`), wagtail-localize (unchanged), drf-spectacular, next-intl, Playwright (pictures
and E2E). No new package.

**Storage**: PostgreSQL (existing snippet tables, rows added); static files `apps/api/cms/static/cms/block-previews/`.

**Testing**: pytest (session field, edit-link permissions, copies + backfill + seeds twice, transliteration samples,
slug forms, picker help completeness, page descriptions); Vitest (shell-script paths vs OpenAPI, labels in both
languages, `EditMark` markup); Playwright (`staff-links.spec.ts`, `admin-picker-help.spec.ts`).

**Target Platform**: the home server (production VM) and the dev VM; browsers per the existing Playwright projects.

**Project Type**: web application (`apps/api` + `apps/web`).

**Performance Goals**: home JS unchanged (≤ 150 KB, ~37 B margin today); CLS ≤ 0.1; LCP ≤ 2.0 s; edit-link answer
≤ 100 ms (one page lookup + permission check).

**Constraints**: no client component or shell client import changes; public pages stay ISR and identical for every
visitor; admin rules (2FA policy, page permissions) unchanged; slugs stay ASCII.

**Scale/Scope**: ~45 block types, 14 page types, 7 snippet kinds, ~10 web routes get a page mark.

## Constitution Check

*GATE: passed before Phase 0; re-checked after Phase 1 design (below).*

| Principle | How this slice complies |
|---|---|
| I. API-first | `can_admin`, the edit-link answer and `page_id` are API fields in OpenAPI; the permission decision is Wagtail's on the server. The shell script uses plain `fetch` (exception a); the existing test that checks its API paths against the schema gains the new path. |
| II. Spec Kit slices | This spec → plan → tasks; branch `018b-editor-comfort`; demoable in the dev stack. |
| III. Tests | Each story has pytest and/or Playwright acceptance tests (Technical Context, research R7, R11). Copies and slug rules are domain logic, tested first. |
| IV. Bilingual | New UI strings in en + hi (`common.adminWorkspace`, `common.editThisPage`); `just i18n-check`. Admin texts (descriptions) are English, like the rest of the admin. No new block; block library unchanged. |
| V. Premium, accessible, fast | Kit classes and tokens only; pill keyboard-reachable, 44 px target, AA in both themes; no JS added; CLS-safe (fixed position, inside popover). |
| VI. Secure and private | Links are shortcuts; `/cms-admin/` still enforces staff + TOTP + MFA-this-session. The edit-link endpoint returns 404 for every refusal (no information), is throttled, `no-store`. No personal data added. Every copy is audit-logged with Wagtail's log (`wagtail.create`): during an admin save the log context records the editing user; the backfill logs with no user (system). |
| VII. Self-hosted ops | Backfill runs in `setup_site` (every deploy, home-cloud Contract 7); no new service. Pictures are static files in the API image. |
| VIII. Simplicity | Built-ins first (`page_description`, block previews, `TitleFieldPanel`); one ~80-line transliterator instead of a library whose output doesn't fit (R9). |
| IX. Automate | `just block-shots` retakes pictures; tests catch missing help; the `new-cms-block` skill gains the help + picture steps. |

**Post-design re-check:** no violations; nothing for Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/018b-editor-comfort/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md
├── contracts/ (api.md · web.md · admin.md)
├── checklists/requirements.md
└── tasks.md (next: /speckit-tasks)
```

### Source Code (repository root)

```text
apps/api/
├── accounts/views.py                 # SessionUserSerializer.can_admin; PageEditLinkView (me/pages/{id}/edit-link/)
├── accounts/urls.py · config/settings/base.py (throttle scope edit_link)
├── core/transliterate.py             # to_latin() (R9)
├── core/slugs.py                     # SlugFromTitleMixin, free-slug helpers
├── core/translations.py              # COPIED_SNIPPETS, ensure_copies(), ensure_all_copies(), translate_copy() (+ core/wagtail_hooks.py: after_create_snippet)
├── core/management/commands/ensure_translations.py · setup_site.py (calls ensure_all_copies)
├── cms/blocks/help.py                # BLOCK_HELP, apply_picker_help()
├── cms/blocks/streams.py (+ lesson/article/section/columns streams)  # call apply_picker_help
├── cms/templates/cms/block_preview.html
├── cms/static/cms/block-previews/*.jpg
├── cms/api.py · courses/api.py · blog/api.py · qa/* · donations/* (page_id in payloads)
├── */models.py                       # page_description on 14 page models; TitleFieldPanel on snippet slugs
├── */forms.py                        # SlugFromTitleMixin on page and snippet forms
├── blog/management/commands/seed_blog.py · courses seeds · cms seed_content.py · institute/content.py ·
│   cms/layout_sample.py              # update the signal's copy instead of creating one
└── */tests/                          # test_session_can_admin, test_edit_link, test_translations, test_transliterate,
                                      # test_slugs_*, test_picker_help
apps/web/
├── src/components/shell/SiteShell.tsx       # <template data-staff-menu>, <a data-staff-edit> (server)
├── src/components/shell/EditMark.tsx        # <span hidden data-edit-page>
├── src/components/shell/enhance-script.ts   # staff handler (menu clone, edit-link fetch, pill)
├── src/app/[locale]/(site)/…/page.tsx       # EditMark on ~10 routes (research R3)
├── src/app/[locale]/(site)/dev/blocks/page.tsx  # data-shot wrapper on each type's first example
├── messages/en.json · hi.json               # common.adminWorkspace, common.editThisPage
├── e2e/staff-links.spec.ts · e2e/admin-picker-help.spec.ts
└── e2e/tools/block-shots.spec.ts · e2e/tools/playwright.blockshots.config.ts
justfile                                     # block-shots recipe
.claude/skills/new-cms-block/                # help sentence + picture steps
docs/06-cms-blocks.md · docs/05 · CLAUDE.md  # short notes at wrap-up
```

**Structure Decision**: the existing web application layout; shared helpers (`transliterate`, `slugs`,
`translations`) go in `core` because pages and snippets of four apps use them.

## Delivery order (stories)

1. **US2 Hindi copies** (P1, smallest, unblocks the Owner's Hindi articles now): `core/translations.py`, receivers,
   backfill + `setup_site`, seed updates, tests.
2. **US1 Links** (P1): session field, edit-link endpoint, `page_id` in payloads, `gen-client`, `EditMark`, shell
   pieces and script, labels, E2E; measure home JS before/after.
3. **US4 Slugs** (P2): transliterator (test-first with the sample list), mixin on forms, `TitleFieldPanel`s, tests.
4. **US3 Picker help** (P2): `help.py`, stream hook, preview template, `/dev/blocks` `data-shot`, `just block-shots`,
   pictures committed, completeness test, skill update.
5. **US5 Page types** (P3): `page_description` × 14, test.

## Risks

- **Seeds and the new signal** (R8): a seed that creates a Hindi row with an existing `translation_key` would fail.
  Mitigation: seeds update the copy; the suite runs each seed twice; `just seed` in CI stack build.
- **Chooser locale**: Wagtail's snippet chooser on a Hindi page lists Hindi items; verified by the E2E chooser step,
  not assumed.
- **Popover insertion**: React owns `#account-menu`'s children; inserting one extra node before its last child is
  safe because the panel is only re-rendered on sign-in state change (which reloads the page on sign-out). E2E covers
  opening the menu twice and navigating client-side.
- **Picture drift**: pictures can go stale when a block's look changes; the `new-cms-block` skill and `/slice-wrapup`
  run `just block-shots`; staleness never breaks the site.

## Complexity Tracking

No constitution violations.
