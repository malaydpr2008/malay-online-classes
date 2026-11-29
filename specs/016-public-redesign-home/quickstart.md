# Quickstart: Public Redesign & Home Page (Slice 016)

Validation guide. Runs on the dev PC (Docker Desktop + the database hub) or the CI stack; this Linux laptop has no
Docker or `just`, so it cannot run these.

## Prerequisites

```bash
just dev-restart          # after switching to 016-public-redesign-home
just migrate              # institute/0001_initial
just seed-cms --force     # new home composition, draft InstitutePage, PartnerInstitute, two Instructors
just seed-courses         # so the featured-courses row has content
just gen-client           # SiteChrome.institute, Link from WhatsApp targets
```

## Scenarios

1. **Band (US1)**: open `http://127.0.0.1:3000/` and `/hi`. After the featured courses: label, "Shreeji Tutorials",
   the teaching line, three numbers, two teachers, "New batches from April 2027", "WhatsApp us". "See Shreeji Tutorials"
   is **absent** (the institute page is a draft). "WhatsApp us" href starts `https://wa.me/919468739118?text=`; the
   Hindi page's message is Hindi. Contract: [contracts/home-composition.md](contracts/home-composition.md).
2. **Hidden until live (US3)**: in `/cms-admin/` publish the draft "Shreeji Tutorials" page (under Home). Within a
   minute, the header shows "Shreeji Tutorials", the hero shows "Visit Shreeji Tutorials", the band shows "See
   Shreeji Tutorials", and `/institute` renders the page. Unpublish it: all three disappear again.
3. **Contact in one place (US2)**: Settings → Partner institute. Set open days Mon–Sat; save. The footer shows
   "10 am – 8 pm · Mon–Sat" (en) and the Hindi equivalent on `/hi` within a minute. Enter `94687abc` as WhatsApp: the
   form refuses it. Clear the number: "WhatsApp us" disappears from the band and the footer.
4. **Phone Menu (US3)**: at 360 × 740, open the Menu: Shreeji Tutorials (once published) and Donate first; tab bar
   unchanged.
5. **Donations (US4)**: home strip before the FAQ, no QR, no amounts, no taller than a course-card row (360 and 1280 px).
   Open a course's last lesson: "Liked this course? Support free classes" links to `/donate`. No pop-ups anywhere.
6. **Mantine record (US5)**: on the CI stack, `just mantine-measure` prints the table in
   [contracts/mantine-measurement.md](contracts/mantine-measurement.md); `docs/adr/0015-mantine-public-site.md` holds
   those numbers with status Proposed. `git diff main -- apps/web/package.json` is empty.

## Checks

```bash
just verify --fast        # lint, types, unit (incl. hours formatter, no-mantine guard), API tests, i18n
just verify               # + E2E (home-band, institute-links, donations-placement) — CI-like stack, --workers=2
just lighthouse           # advisory locally; CI decides: home script ≤ 153,600 B, LCP ≤ 2.0 s, CLS ≤ 0.1
/ui-review /              # en and hi, light and dark
```
