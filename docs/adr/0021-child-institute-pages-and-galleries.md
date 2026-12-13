# ADR-0021 · Child institutes compose their own pages from our blocks and keep sub-galleries under the Shreeji gallery
- **Status:** Proposed · 2026-12-13 (owner's decision on *what*; the *how* below is the leaning, settled in slice 026d's plan).
  Builds on ADR-0020 and ADR-0019.

## Context
After ADR-0020 the institute service carries the Shreeji Tutorials name. The owner then decided (2026-12-13):
- **Shreeji Tutorials is both the brand and a centre.** It is the parent of every other institute in the service, and also
  an institute itself (the Dungarpur centre, already the first tenant in `setu`).
- Other institutes are **child institutes** under the brand.
- The gallery `/institute/gallery` belongs to the brand and keeps Shreeji's own collections. It gains a **sub-gallery for
  each child institute**, which the institute uploads and manages itself.
- A child institute **designs its own public page** from the blocks and content we provide (layouts, sections, cards,
  buttons and so on), not only the fixed fields of slice 025 (about, hours, teachers, pictures).

Today the brand page `/institute` and its gallery are Wagtail pages (app `institute`, edited by our staff in `/cms-admin/`).
A child institute's public page is a `setu.PublicPage` with fixed fields: draft → owner's check → live, published as a
version. Institute people never enter `/cms-admin/` (docs/11 part 2), and our staff never see an institute's records
(V6).

## Decision (owner, 2026-12-13)
1. Addresses: `/institute` is the brand page; `/institute/gallery` the brand gallery; `/institute/{slug}` a child
   institute's public page; `/institute/gallery/{slug}` its sub-gallery. The service's own sub-paths (registration, work
   area, joining, the student and parent page) are reserved names under `/institute/` that no institute slug or CMS page
   may take (slice 026c fixes the list).
2. A child institute's page is composed from **our block library** by the institute's page manager, and its sub-gallery is
   uploaded by it. Both still pass **the owner's check** before they go public (V11 holds), and the guardian-consent rule for
   photos showing students applies as on the brand gallery.
3. Shreeji Tutorials (as a centre) keeps its brand page and gallery as Wagtail pages edited by our staff.

## Leaning on the how (to be settled in 026d's `/speckit-plan`)
- **Edit in the institute's work area, not in `/cms-admin/`.** A block editor inside `/institute/…/work` stores the page as
  StreamField-shaped JSON on `PublicPage`'s versions, **checked by the same block classes** (`PageBodyBlock().clean()` on an
  allowed subset) and drawn by the same web block components. That keeps ADR-0019's walls, the owner's version check and
  the rule that institute people never enter our admin.
- **Sub-galleries are `setu` tenant rows** (built on `PagePicture`), private until the owner's check, served through the
  service's checked views; the brand gallery page lists the live ones.
- **Allowed blocks are a list**, not the whole library: no blocks that read our own data (donations, course rows, blog rows,
  supporters wall) or that could carry payment details (V4).

## Rejected (for now)
- **Scoped Wagtail access for institute page managers** (one page subtree per institute): it opens `/cms-admin/` to people
  outside our staff, who would need our TOTP policy (ADR-0006), and Wagtail's permissions are not ADR-0019's tenant walls.
- **Free HTML or our full block library:** unsafe content and blocks that leak our own data or money details.

## Consequences
- 026c (rename and addresses) reserves `/institute/{slug}` and `/institute/gallery/{slug}` and redirects
  `/institutes/{slug}` there; 026d builds the block editor and the sub-galleries.
- The block library gains a notion of "allowed for institutes"; a test keeps the list explicit.
- Hindi and English for child pages follow the existing two-language rule of `PublicPage`.
