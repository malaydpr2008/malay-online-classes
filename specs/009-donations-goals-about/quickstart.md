# Quickstart: Donations + Goals/About (Slice 009)

## Prerequisites

`just dev-restart` after switching to the branch; `just dev-up` once (new devDependency `jsqr`); `just migrate`.

## Seed

```sh
just seed-cms           # adds /about and /donate (en + hi), Donate in nav, About in footer; --force also resets home
just seed-courses       # instructors for the spotlight
just seed-donations     # test UPI settings (dev only: test@upi), 12 reports in every state (2 approved for the wall)
```

## Check by hand

1. `/donate` and `/hi/donate`: heading, goal progress (25 %), UPI card, timeline, supporters wall (2 names, no amounts),
   FAQ. Desktop: QR visible, no pay button. DevTools device mode (Pixel): "Pay with UPI app" link
   `upi://pay?pa=test%40upi…` — check `pa` is `test@upi` (the `@` may be literal), QR under "Show QR code".
   DevTools iPhone UA: Google Pay / PhonePe / Paytm / Other UPI app buttons.
2. Copy next to the UPI ID → "Copied" announced.
3. "I donated — tell us" → `/donate/tell-us?utm_source=…` form: submit amount 500, name, message, wall ticked → thanks.
   Submit 6 times in an hour → "Please try again later."
4. `/cms-admin/` as Admin → Donations: the new report (flagged if it had a link); bulk "Approve for wall" → `/donate`
   shows it within seconds. As a Content Editor: no Donations menu, URL → 403.
5. Site settings: switch "Prefill amounts" on → amount chips become `upi://…&am=500.00` links.
6. Clear the UPI ID → `/donate` card disappears, home compact card shows only "Ways to give".
7. `/about`: instructor spotlight (grid), partner strip greyscale → colour on hover/focus.
8. Home: compact card above FAQ, no QR. A course page: "Support free learning" card.

## Automated

```sh
just verify --fast                  # lint, types, unit + API tests (incl. QR decode, UPI link builder)
just verify                         # + E2E donate.spec.ts, about.spec.ts
just lcp-compare                    # home and /donate vs main
```

## Real devices (wrap-up, R14)

Production build → set a real VPA → `just share-tunnel` → owner checks Android (generic button, amounts on/off) and
iPhone (each app button, Other) up to the payment screen, and scans the laptop QR with ≥ 3 apps in light and dark
theme → record in `validation.md` → `just share-tunnel down` → restore settings.
