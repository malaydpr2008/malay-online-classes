# Plan: A clearer site (026b)

**Spec**: `spec.md` · **Research**: `research.md` · Owner's go to build is still owed (2026-12-13).

## Approach
- **API** (`apps/api/cms`): site chrome gains `sections: {courses, paths, answers, blog}` (true when something is public),
  from `public_courses()`, `public_paths()`, `public_questions()`, `public_articles()`; `SiteSectionsSerializer`; regenerate
  the client (`just gen-client`). No model or migration.
- **Grouping** (`config/nav.ts`): `groupNav(items, sections)` turns the CMS links into entries `link | group(learn|read)` by
  address; adds Learning paths under Learn when paths exist; drops empty sections (never Courses). Pure, unit-tested.
- **Header**: a client `NavMenu` renders entries; a group is a `<button popovertarget>` and a `popover="auto"` panel of
  links (same pattern and kit classes as the account menu, no new library), panel closes on link click.
- **Phone Menu** (`MenuSheet`): headed lists per group, then Settings: language, text size, theme. Theme leaves the desktop
  header for a small "Display" popover (text size + theme).
- **Tab bar**: labels 13 px; the Answers tab shows only when answers exist.
- **Text size**: the shell script's reader size (`moc-reader-size`, `data-reader-size`) becomes site-wide (Normal, Large,
  Larger) via the root font size, so rem-based text grows everywhere.
- **Catalog**: `CatalogView` shows a "first courses are on their way" state when nothing is public, and lists courses when
  rows are empty but courses exist.
- **Small fixes**: footer hides "Follow us" without accounts; blog chip count gets "N articles" for screen readers; Hindi
  wording (one word for Answers, translated category names, the batch line).

## Checks
Unit (groupNav, sections payload), E2E (header panels by keyboard, phone Menu groups, 360 px with Larger text, axe on main
pages in both languages), home JS budget and Lighthouse in CI.
