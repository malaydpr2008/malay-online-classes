# ADR-0020 · The institute service moves under Shreeji Tutorials and takes its name
- **Status:** Accepted · 2026-12-13 (owner). Changes `docs/11-vidya-setu.md` decision V2; keeps ADR-0019.
- **Built by:** slice 026c (names and addresses), through the Spec Kit pipeline. No code changes before its spec.

## Context
Slices 024 to 026a built the institute service as **Vidya Setu**: its own name, its own section of the website
(`/vidya-setu`, `/setu/…`, `/institutes/{slug}`) and its own staff menu, with Shreeji Tutorials as an ordinary first
tenant. The Shreeji Tutorials page `/institute` (slices 016 and 017, app `institute`) stood beside it and was only
linked to it.

The owner decided on 2026-12-13 that everything is done under Shreeji Tutorials: the Shreeji Tutorials page handles the
whole institute idea, and the name Vidya Setu goes away.

## Decision (owner, 2026-12-13)
1. **One name.** People see **Shreeji Tutorials** (in Latin letters in both languages, owner 2026-12-13) wherever they saw Vidya Setu: pages, menus, the staff
   menu, Telegram texts, emails, PDFs, in both languages. "Vidya Setu" is no longer shown anywhere.
2. **One home.** The Shreeji Tutorials page `/institute` is the entry to everything: registration, the student and parent
   page, the work area. The service's addresses move under `/institute/…`; the old `/vidya-setu`, `/setu/…` and
   `/institutes/…` addresses answer with permanent redirects, so printed slips and QR codes keep working.
3. **Others may still join.** The service stays able to hold several institutes under the Shreeji Tutorials brand
   (decision V1 holds). Shreeji Tutorials is both the brand and a centre; the others are child institutes
   with pages at `/institute/{slug}` and sub-galleries under `/institute/gallery` (ADR-0021).
4. **The code keeps its names.** The Django app `setu`, its models, tables, permission `setu.run_setu`, API paths
   `/api/v1/setu/…` and settings stay. Only what people see and the web addresses change. No data migration in production.
5. **Coins stay with Malay Online Classes.** Programs, the coin book, coin cards and the later game profile (slice 027 and
   on) belong to the whole website. Shreeji Tutorials (and any institute in it) is one place that registers programs and
   hands out cards; our own events can do the same.

## Rejected
- **Renaming the code as well** (`setu` → `shreeji`): a migration of every table, the composite keys of ADR-0019, the
  permission and the API client, for no change people can see. Can be done later in a slice of its own if ever needed.
- **A new address `/shreeji-tutorials`:** `/institute` is already linked everywhere by page-chooser links, has search and
  sharing history, and is what the institute prints.
- **Shreeji only (dropping other institutes):** the owner keeps the door open.

## Consequences
- ADR-0019 (institutes apart in code) stays in force unchanged: other institutes may still join.
- `/institute` becomes both a CMS page (app `institute`, editors compose it) and the door to the service (app `setu`).
  Routes under `/institute/…` must not collide with CMS children such as `/institute/gallery`: the slice reserves the
  service's sub-paths and the page forms refuse them as slugs.
- `RESERVED_SLUGS`, the sitemap, `noindex` rules, the CSP-free redirects and every E2E spec that walks Vidya Setu change in
  slice 026c; specs and validation files of slices 024 to 026a keep the old name as history.
- The coin slice (027) is written for the whole website, not inside the institute area.
