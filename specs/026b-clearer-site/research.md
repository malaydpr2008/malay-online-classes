# Research: A clearer site (026b)

Walk done 2026-12-13 from outside (pages fetched as text, not a real phone) and in the code at `015b00e`.
A phone check by the owner is still owed (SC-005).

## R1 · What was checked and how
- Pages: `/`, `/hi`, `/courses`, `/answers`, `/blog`.
- Code: `components/shell/*` (header, tab bar, Menu, footer, theme switch, account menu), `config/nav.ts`,
  `cms/models.py` NavigationMenu, `components/courses/CatalogBrowser.tsx`, `components/blog/BlogListView.tsx`,
  `styles/tokens.css`, `messages/hi.json`.
- Measure against WCAG 2.2 AA, with extra weight on phones, weak eyes and Hindi.

## R2 · Findings ruled out (text-fetch artefacts, the code is right)
- "MMalay Online Classes": the "M" tile is `aria-hidden`; screen readers hear the name once.
- "%100%", "/724/7": the stats block has a hidden animated copy and one screen-reader copy; only text extraction joins them.
- "Theme" as a bare label: it is a `fieldset` with a hidden legend and labelled radios.
- `lang` on Hindi pages: set on `<html>` by `LocaleDocument`.

## R3 · Findings kept (in `spec.md`, ranked)
1. Empty sections: catalog shows results only when `showResults` (a filter or search is applied); with none, only the CMS
   intro shows, which is empty. Answers shows "0 answers". Blog has one article.
2. `NavigationMenu.items` is a flat StreamField of links, `max_num=6`; five used.
3. Tab bar `text-[0.6875rem]` (11 px); NavLinks header `text-sm`; footer `text-sm`; ThemeToggle `min-h-10 min-w-10` icon-only.
4. Footer placeholders: `footer.social.*` printed as `<li>` text when no social URL is set. Blog chip: `{name}<span>{count}</span>`.
5. Hindi: "जवाब" (nav) vs "वीडियो उत्तर" (preview alt); category names not translated.
6. Text size: applied by the shell script for the lesson reader only.

## R4 · Subheader
Options weighed:
- **A. Site-wide second row** (sticky). Rejected: phones show no header links (tab bar + Menu), so it adds height (~48 px of
  640 px with 64 px header and 64 px tab bar already fixed) without helping most users; one more place to scan on computers.
- **B. Mega menu** (big panels with pictures). Rejected for now: needs more JS or heavy markup in every page; four groups
  of three or four links don't need it.
- **C. Grouped header with small panels + a section bar inside sections that have several pages.** Chosen. Native `popover`
  (already used by the account menu) keeps JS near zero; the panel is a disclosure (button + list of links), not an ARIA
  `menu`, which is the pattern WAI recommends for site navigation.

## R5 · Patterns to follow
- WAI-ARIA Authoring Practices, Disclosure Navigation Menu example (buttons with `aria-expanded`, plain links, Esc closes).
- WCAG 2.2: 1.4.4 Resize text, 1.4.10 Reflow, 1.4.12 Text spacing (Devanagari needs line height ≥ 1.6), 2.4.11 Focus not
  obscured (sticky header and tab bar must not cover the focused item: `scroll-padding`), 2.5.8 Target size (≥ 24 px,
  we keep 44 px), 3.2.3 Consistent navigation.
