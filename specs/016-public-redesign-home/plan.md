# Implementation Plan: Public Redesign & Home Page (Slice 016)

**Branch**: `016-public-redesign-home` | **Date**: 2026-11-27 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/016-public-redesign-home/spec.md`

## Summary

The home page introduces the partner institute, Shreeji Tutorials, with a band composed of four existing server-rendered
blocks on the `accent` theme (heading, stats, instructor spotlight, CTA banner), placed after the featured courses in a
new default composition. A new `institute` app adds two things: a draft `InstitutePage` that owns the reserved slug
`institute`, so every link to it (header menu, hero, band) is hidden by the existing "page not live → no link" rule
until slice 017 publishes it; and a translatable `PartnerInstitute` record in the Settings menu (name, address,
WhatsApp, phone, opening hours, WhatsApp message). `LinkBlock` gains a WhatsApp target whose `wa.me` URL the API
builds from that record. The footer shows the institute's contact with hours formatted per language on the web server.
Donations reuse slice 009's pieces, plus one server-only line on a course's last lesson. Mantine is measured in a
throwaway worktree by one script, and ADR-0015 proposes the adoption option and budget; the web app gains no
dependency and no client code, so the home script bytes stay where they are.

## Technical Context

**Language/Version**: Python 3.13, TypeScript strict

**Primary Dependencies**: Django 5.2, DRF, drf-spectacular, Wagtail 8.1, wagtail-localize (existing); Next.js 16,
next-intl (existing). No new runtime dependency. Mantine (`@mantine/core`, `@mantine/hooks`, exact versions pinned in
the measurement script) is installed only inside the throwaway measurement worktree.

**Storage**: PostgreSQL (hub DB `malay_online_classes_db`): new tables `institute_institutepage`,
`institute_partnerinstitute`. No new Redis use.

**Testing**: pytest, Vitest, Playwright + axe, Lighthouse CI

**Target Platform**: Docker on the Windows dev PC; home Ubuntu server later. This Linux laptop (no Docker, no `just`)
can edit and review but not run the stack.

**Project Type**: Web application (`apps/api`, `apps/web`, `packages/api-client`)

**Performance Goals**: home script ≤ 153,600 B with ~0 B change; LCP ≤ 2.0 s (element stays the hero headline);
CLS ≤ 0.1; settings changes visible within 1 minute (existing revalidation)

**Constraints**: no new client components, providers, dependencies or shell-script handlers on the home page; blocks
are server components; `Link` from `@/i18n/navigation` with `prefetch={false}` for new shell/page links; Mantine never
enters `apps/web` in this slice (FR-022)

**Scale/Scope**: 5 user stories, 25 FRs; 1 new app (`institute`) with 1 page type + 1 snippet; 1 block change
(`LinkBlock`); 1 payload addition (`SiteChrome.institute`); 3 web changes (footer group, Menu order, last-lesson line) +
1 server-only formatter; seed/setup composition; 1 measurement script + ADR

## Constitution Check

*Gate: passed before Phase 0, re-checked after Phase 1 design.*

| Principle | How this slice complies | Status |
|---|---|---|
| I. API-first | WhatsApp URLs, link visibility, the institute record and hours data come from the API ([contracts/site-api.md](contracts/site-api.md)); the web only renders and formats | ✅ |
| II. Vertical slices | Spec Kit flow; branch = spec folder; demoable with `just seed-cms --force` | ✅ |
| III. Test-first | Link resolution, the partner record, hidden-until-live and the hours formatter are unit-tested with the code; each story has E2E (below) | ✅ |
| IV. Bilingual, structured | Band text, record text and new UI strings in en + hi; record translated with wagtail-localize; composition from library blocks | ✅ |
| V. Premium, accessible, fast | Tokens and existing themes only; axe on `/` and `/hi`; 44 px targets at 360 px; no client code, budgets unchanged (R11) | ✅ |
| VI. Secure, private | Settings record editable only by roles that edit snippets in the Settings group (Admin); no personal data; no photos of children | ✅ |
| VII. Self-hosted | No third-party script; WhatsApp is a plain link; measurement runs on our CI stack | ✅ |
| VIII. Simplicity | Reuses link visibility, snippet translation, revalidation and existing blocks; one new app that slice 011 extends | ✅ (deviations below) |
| IX. Automate | `/new-api-resource` not needed (no new endpoint); `just mantine-measure`; seeds and setup from one content module | ✅ |

Post-design re-check: no new violations.

## Complexity Tracking

| Deviation | Why needed | Simpler alternative rejected because |
|---|---|---|
| A page type with no content yet (`InstitutePage` draft) | links must hide until `/institute` is live (clarification 1) without new link logic (R1) | a manual "is live" switch can drift; URL special-casing couples `link_payload` to one path |
| Partner contact as a translatable snippet, not `SiteSettings` columns | name, address and message need Hindi through wagtail-localize (R2) | `_hi` columns bypass the translation workflow (constitution IV) |
| Band as four blocks instead of one | composition first (FR-005); no new component or JS | a dedicated block is the fallback if `/ui-review` finds it doesn't read as one band |

## Project Structure

### Documentation (this feature)

```text
specs/016-public-redesign-home/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md (next)
├── contracts/site-api.md · contracts/home-composition.md · contracts/ui.md · contracts/mantine-measurement.md
└── checklists/requirements.md
```

### Source Code (repository root)

```text
apps/api/
├── institute/                      # new app (slice 011 extends it)
│   ├── models.py                   # InstitutePage, PartnerInstitute
│   ├── content.py                  # owner facts: partner record, teachers, band text (en/hi)
│   ├── api.py                      # institute_payload(language), whatsapp_href()
│   ├── signals.py                  # revalidate on PartnerInstitute save/delete
│   ├── wagtail_hooks.py            # snippet in the Settings group
│   └── tests/                      # test_api, test_page, test_models
├── cms/blocks/common.py            # LinkBlock: whatsapp target
├── cms/api.py · cms/serializers.py # SiteChrome.institute; PagePathsView includes InstitutePage
├── cms/models.py                   # RESERVED_SLUG_OWNERS["institute"]
├── cms/seed_content.py             # FR-001 composition + band
├── core/management/commands/setup_site.py   # same composition, draft InstitutePage, record, teachers
├── sharing/sitemap.py              # list the live InstitutePage
└── workspace/menu.py               # place the new snippet (test_every_item_is_grouped)

apps/web/src/
├── components/shell/SiteShell.tsx  # Menu order (server)
├── components/shell/Footer.tsx     # partner institute group (server)
├── lib/hours.ts                    # formatter (server only)
├── config/nav.ts                   # fallback drops /institute
├── app/[locale]/(site)/courses/[course]/[lesson]/page.tsx   # last-lesson support line
├── components/donations/SupportLine.tsx
└── messages: en.json, hi.json

apps/web/tests/unit/  hours.test.ts · menu-order.test.ts · no-mantine.test.ts
apps/web/e2e/         home-band.spec.ts · institute-links.spec.ts · donations-placement.spec.ts
scripts/experiments/mantine/  measure.sh · variant-a.patch · variant-b.patch · variant-c.patch
docs/adr/0015-mantine-public-site.md
```

**Structure Decision**: existing web-application layout; one new Django app `institute`, because slice 011 builds the
institute domain there and the page type belongs to it.

## How each acceptance criterion is proven

| Spec item | Proof |
|---|---|
| US1, FR-001–005, SC-001 | `test_seed` (order, themes, link kinds); E2E `home-band` en/hi (contents, position below featured courses, within 5 screen heights at 360 × 740, no horizontal scroll, 44 px buttons, axe) |
| US1 sc. 2, FR-007–008, SC-002 | `test_links` (WhatsApp href per language, omitted without number); E2E asserts the `wa.me` href and absence without a number |
| US2, FR-009–012, SC-005 | `institute/tests/test_models` (validation, synchronised fields), `test_api` (payload), signal test (revalidation scheduled); Vitest `hours`; E2E footer en/hi |
| US3, FR-013–014 | `test_page` (draft → links omitted, resolve 404; live → present); E2E `institute-links` (absent on seed; Menu order at 360 px); Vitest `menu-order` |
| US4, FR-015–019, SC-004 | E2E `donations-placement` (strip height vs course-card row at 360/1280, last-lesson line, Donate in header/Menu/footer, no dialog) |
| US5, FR-020–022, SC-006 | `just mantine-measure` output in ADR-0015; Vitest `no-mantine` guard |
| FR-023, SC-007 | `just i18n-check`; `/ui-review /` en and hi |
| FR-024, SC-003 | Lighthouse CI (script ≤ 153,600 B, LCP ≤ 2.0 s, CLS ≤ 0.1) on `/` and `/hi` |
| FR-025 | `test_seed`: band facts equal `institute/content.py`; no images on teacher records |

## Performance budgets

Zero new script on the home page: the band and strip are existing server blocks; the footer group and formatter are
server code; the Menu order is RSC data; `MenuSheet`, `NavLinks` and the shell script are untouched. Expected script
bytes: unchanged (~153,563 B). The LCP element stays the hero headline (the band starts below the fold). The new
HTML adds roughly 2–3 KB to the home document, which is not part of the script budget. If CI shows any script growth,
the change that caused it is reverted, not the budget raised.

## Open items carried, not blocking

- Open days, the Hindi spelling of the name and the Hindi band copy need the owner's confirmation; they are CMS data.
- The measurement needs the CI stack (dev PC `moc-ci` WSL or the gate toolbox); its numbers, not local ones, go in the ADR.
