# Validation Record: A clearer site (Slice 026b)

Built on the first PC (trusted again, home-cloud D24) after the owner's go on 2026-12-21. Local checks ran against
the CI-like stack (`compose.ci.yml`, port 8091); the full E2E run, Lighthouse and the JS budget are decided by GitHub's
CI (label `full-ci`).

| Criterion | Measured by | Status |
|---|---|---|
| US1-1/2 Learn opens by click, Enter; Tab goes through its links; Esc and a click outside close it, focus back | `e2e/nav-groups.spec.ts`, green in CI (Chromium; WebKit without the Tab step, Safari tabs to links only by choice) | ✅ local |
| US1-3 Hindi header on one line at 1024 px, no word cut | `nav-groups.spec.ts` (row height, no clipped item) | ✅ local |
| US1-4 phone Menu: headed groups, then Settings | `nav-groups.spec.ts` en + hi; `institute-links.spec.ts` | ✅ local |
| US1-5 the live menu shows Learn, Blog, Shreeji Tutorials, Donate | `tests/unit/group-nav.test.ts`, `nav-groups.spec.ts`, `blog.spec.ts` | ✅ local |
| US2-1 no live course: "the first courses are on their way" with the menu's other doors | `CatalogView` `ComingSoon` (the CI seed has courses: checked by reading) | ✅ by reading |
| US2-2 `/courses` lists courses with no filter | `nav-groups.spec.ts`; empty rows fall back to the list | ✅ local |
| US2-3 empty paths, answers, blog leave the menus | `cms/tests/test_site_api.py` (sections), `group-nav.test.ts` | ✅ |
| US3-1 tab labels ≥ 13 px | `nav-groups.spec.ts` | ✅ local |
| US3-2 header, panels, footer ≥ 16 px | `nav-groups.spec.ts` (computed sizes) | ✅ local |
| US3-3, SC-002 Larger text on every page, kept, no sideways scroll at 360 px | `nav-groups.spec.ts` (8 pages, en + hi). It found the tab bar 9 px and the Hindi header 20 px too wide at Larger: tabs now shrink and wrap, the header spacing is tighter on phones and the Hindi Sign in reads "साइन इन" | ✅ local |
| US4-1 no "Follow us" without accounts | `Footer` renders the list only with links; `shell-cms.test.tsx` keeps the real links | ✅ |
| US4-2 chip read as "Religion, 1 article" | `nav-groups.spec.ts` (accessible name) | ✅ local |
| US5-1 Hindi menu words; one word for Answers (जवाब) | `messages/hi.json` (`nav`, `qa`, `search`), `just i18n-check` | ✅ |
| US5-2 the owner's Hindi reading on a phone | the owner: "Hindi looks fine" (2026-12-21) | ✅ owner |
| FR-004 section bar in Shreeji Tutorials, wraps at 360 px | `InstituteSectionBar`, `nav-groups.spec.ts` | ✅ local |
| SC-001 axe: home, courses, answers, blog, institute, open panels and Menu, en + hi | `nav-groups.spec.ts`, `shell.spec.ts` | ✅ local |
| SC-004 home JS ≤ 150 KB, LCP ≤ 2.0 s, CLS ≤ 0.1 | Lighthouse in CI, every leg, median of 3 (run 50685506763). The first two runs failed the budget: 153,648 B, then 153,637 B; the menu's class strings now come from the server Header. Local advisory build after the fix: 153,283 B | ✅ CI |

## Notes
- **Blog category names on Hindi pages** come from each category's Hindi copy; the copies made by `translate_copy`
  still carry the English name ("Religion"). That is content: rename them in `/cms-admin/` → Blog categories (Hindi).
- The share cards keep "निःशुल्क" (`sharing/cards.py`): changing it changes every Hindi card image and the golden
  image; left for the owner's reading.
- The Scriptures link and tab arrive with 026e; Read already gathers `/scriptures` with the blog.
- Local E2E (CI-like stack): `nav-groups`, `shell`, `institute-links`, `blog`, `home-band`, `donations-placement`:
  129 passed, 3 skipped (desktop/mobile-only). API: `cms`, `institute`, `qa` pytest passed; web unit 910 passed.
- Removed: `menuOrder` (016's "Shreeji Tutorials, then Donate first" in the phone Menu), replaced by the headed lists.

## CI
PR #68, run 50685506763 on `e5f6a45`: all 22 checks green (API, Web, Contract, E2E 3 shards, 14 Lighthouse legs).
What the earlier runs caught:
- Home JS 48 B, then 37 B over the budget (see SC-004).
- `setu.spec.ts`: axe target-size on the 20 px attendance day checkboxes beside the sticky header. Kit checkbox and
  radio are now 24 px (`ui/choice.tsx`).
- `share.spec.ts`, `footer-institute.spec.ts`: they expected the old Hindi word and the empty "Follow us" column.
- `workspace-telegram-events.spec.ts` once lost a page to a navigation mid-step (passed on retry; not this slice).
