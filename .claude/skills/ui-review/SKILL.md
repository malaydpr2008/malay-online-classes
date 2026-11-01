---
name: ui-review
description: Review a page or component against the Malay Online Classes design and UX checklist (premium look, en/hi, a11y, performance). Use before marking a UI slice done or when asked to "review the UI".
---

# UI review checklist

Report each item as pass/fail with file:line evidence, then fix only what the user approves.

**Visual:** only tokens are used (no hard-coded colours or sizes) · 8 px spacing rhythm · light and dark both look right · card radius and shadows are consistent · skeleton loaders and empty states exist.
**Language:** no hard-coded strings · Hindi strings exist · Devanagari line-height and wrapping are OK · numbers and dates are formatted per locale.
**Mobile first:** works at 360 px · tap targets ≥ 44 px · the mobile tab bar does not cover content · the player stays sticky.
**A11y (WCAG 2.2 AA):** contrast · focus is visible · keyboard flow · labels and alt text · `prefers-reduced-motion` · captions for video.
**Performance:** server component by default · client islands are minimal · `next/image` with `sizes` · nothing heavy above the fold · no layout shift.
**Rules:** like counts are hidden below the threshold · comments are always visible · share buttons carry UTM parameters.
