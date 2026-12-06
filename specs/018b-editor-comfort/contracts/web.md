# Web contract: Editor comfort (Slice 018b)

## Server-rendered pieces (in `SiteShell`, every page, hidden by default)
```html
<template data-staff-menu>
  <a href="/cms-admin/" class="{AccountMenu item classes}" data-staff-link>Admin workspace</a>
</template>
<a hidden data-staff-edit href="#" class="{pill classes}" suppressHydrationWarning>
  <svg aria-hidden="true">…pencil…</svg><span>Edit this page</span>
</a>
```
- Labels from next-intl (`common.adminWorkspace`, `common.editThisPage`), en and hi:
  en "Admin workspace" / "Edit this page"; hi "एडमिन वर्कस्पेस" / "यह पेज एडिट करें".
- Pill: `position: fixed`, bottom-left (`inset-inline-start`), above the mobile tab bar (`bottom` = tab bar height +
  spacing below `md`), `z-index` below dialogs and above content; tokens only (`bg-surface`, `text-text`,
  `ring-border`, focus ring); min target 44 px; never overlaps the WhatsApp button (bottom right, institute pages).
- The `/cms-admin/` links are plain `<a>` (not `Link`): the admin is not a Next route.

## Page mark (routes that show one admin-managed page)
```html
<span hidden data-edit-page="12"></span>
```
Rendered by `components/shell/EditMark.tsx` (server component) from the payload's `page_id`. Routes: R3 of research.

## Shell script (`enhance-script.ts`) behaviour
1. `window.mocSession` resolves to `user`; if `!user?.can_admin`, nothing more happens (no request, no DOM change).
2. Menu: when `#account-menu` exists (now, or when inserted later), clone `template[data-staff-menu]` content and insert
   it before the menu's last item (Sign out), once.
3. Pill: for the current `[data-edit-page]` value, `GET /api/v1/me/pages/{id}/edit-link/` (once per id per page load);
   200 → set `href = edit_url`, remove `hidden`; 404/429/error → keep hidden. A newly inserted mark (client-side
   navigation) repeats step 3; a page without a mark hides the pill.
4. No other element changes; nothing is stored on the device.

## Guarantees
- No client component changes; no new import in shell client components (ESLint and existing guard tests).
- Visitors and Learners: no extra request; the hidden elements carry only the two labels.
