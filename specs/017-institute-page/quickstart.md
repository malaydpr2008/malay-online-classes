# Quickstart: Shreeji Tutorials Page (Slice 017)

Runs in the server's dev VM (`sudo hc-dev start`, `sudo hc-dev exec malay-online-classes -- just dev-up`).

## 1. Set up

```
just migrate
just seed-cms            # fills and publishes /institute (en + hi) if it was never published; gallery page as draft
just seed-cms --force    # dev only: reset home, donate and /institute to the default composition
just gen-client          # after API changes
```

Expected: `/institute` and `/hi/institute` answer 200; `/institute/gallery` 404 (draft). The header/Menu link, the
home hero's "Visit Shreeji Tutorials" and the band's "See Shreeji Tutorials" show.

## 2. Scenarios to check

| # | Scenario | Expected | Proof |
|---|---|---|---|
| 1 | Phone (390×844), `/institute` | First screen: eyebrow, name, Dungarpur, what is taught, April 2027, "WhatsApp us", "Call" | E2E `institute-page.spec.ts` |
| 2 | Scroll order | hero → stats → teachers → programs (2 groups, 5 cards) → upcoming → FAQ → visit us; no empty testimonial or gallery heading | E2E |
| 3 | WhatsApp hrefs | every WhatsApp button = API `whatsapp_href` in the page language; floating button only on institute pages, phone width | E2E + unit |
| 4 | Remove the WhatsApp number in Settings | all WhatsApp buttons and the floating button disappear | pytest + E2E |
| 5 | Visit us | address, hours "10:00–20:00" style per locale, "Get directions" → maps search for the address; paste a map link → that link | pytest (`directions_href`) + E2E |
| 6 | Network on `/institute` | no request to any map host, no YouTube/player request before tapping a film | E2E (request log) |
| 7 | Run `just seed-cms` twice / after an edit / after unpublish | page unchanged; still unpublished | pytest |
| 8 | Gallery (dev sample: `just seed-cms --gallery-sample`, dev/CI only) then publish the gallery page | section with 3 tabs; filter by program; film plays on tap; `/institute/gallery` shows all | E2E `institute-gallery.spec.ts` |
| 9 | Save a photo with "shows students" and no consent | refused with the consent message | pytest |
| 10 | `/hi/institute` | Hindi texts, Hindi WhatsApp greeting | E2E |
| 11 | JavaScript off | tabs stacked, filter shows all/works by radio, every link works | E2E (`javaScriptEnabled: false`) |
| 12 | Structured data | EducationalOrganization + breadcrumbs + one FAQPage; Rich Results validator clean (owner, via `just share-tunnel`) | unit (`jsonld`) + wrap-up |
| 13 | a11y | axe clean on `/institute`, `/institute/gallery` in en/hi × light/dark | `ui-a11y.spec.ts` routes |
| 14 | Budgets | home JS unchanged; `/institute` LCP ≤ 2.0 s, CLS ≤ 0.1 | CI Lighthouse (new leg) |

## 3. Checks

```
just verify --fast       # while iterating
just verify              # before push (E2E included)
just ui-shots institute  # owner review screenshots → .verify/ui-shots/
/ui-review /institute
```

## 4. Owner checklist at wrap-up (go-live = merge)

- Read `/institute` and `/hi/institute` on a phone; confirm the Hindi texts and the name's Hindi spelling.
- Paste the institute's Google Maps share link in Settings → Partner institute (optional; until then directions search
  the address).
- Confirm the server runs `setup_site` on deploy (coordination R29) or runs it once by hand after the merge.
- If the phone number ever changes: Settings → Partner institute, and FAQ question 4.
