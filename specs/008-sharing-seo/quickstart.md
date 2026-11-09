# Quickstart: Sharing & SEO (Slice 008)

Prerequisites: `just dev-restart` after switching to the branch; `just dev-up` once (the API image gains `libraqm0`); seeds `just seed-cms`, `seed-courses`, `seed-videos`, `seed-qa`.

1. **Cards**: open `http://127.0.0.1:8080/courses/algebra-basics`, read `og:image` from the head, open it: a 1200×630 card with title, "Course" badge, subject colour and cover. Repeat on `/hi/courses/algebra-basics`: Hindi title shaped correctly. Edit the title, publish: the `og:image` URL changes.
2. **Share sheet**: on the course page press Share → WhatsApp / Facebook links carry `utm_source=…&utm_medium=share&utm_campaign=courses/algebra-basics`; Copy link announces "Link copied". On a lesson, pause the video, tick "Start at", copy: the link has `t=`.
3. **Report**: `/cms-admin/reports/shares/` as Admin shows the shares from step 2; as a Content Editor it is not in the menu and answers 403.
4. **Robots/sitemap**: dev has `SEO_INDEXABLE` off → `/robots.txt` is `Disallow: /`. `just e2e-ci` (CI image, indexing on): `/robots.txt` names the sitemap; `/sitemap.xml` lists the sections; each URL answers 200.
5. **Structured data**: `just e2e-ci` runs `seo.spec.ts` (head tags, JSON-LD types, bot user agents) for every page type in en and hi.
6. **External validation (wrap-up)**: `just share-tunnel` → paste the printed URL's pages into the Facebook Sharing Debugger, a WhatsApp chat and the Rich Results test; record results in `validation.md`; `just share-tunnel down`.
7. **Budgets**: `just verify` (home JS unchanged), `just lcp-compare` (course and lesson within 5 %).
