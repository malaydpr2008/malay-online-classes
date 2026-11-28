# Contract: Blocks 9, 24, 25, 30, 35 (Slice 009)

Every block adds the shared fields (`theme`, `spacing`, `width`, `anchor_id`, `visible_on`) and `type`/`id` as in
`specs/002-cms-core-home/contracts/blocks.md`. All are server components in `apps/web/src/blocks/`, registered in
`blocks/registry.ts`, shown in `/dev/blocks` with fixtures in `blocks/fixtures.ts`. Pages only (not the lesson subset).

## #24 `UpiDonationBlock` → `UpiDonation.tsx`

```ts
{ variant: "full" | "compact"; heading: string; appeal: string;
  upi: UpiPayload | null;                                   // from SiteSettings (donations-api.md)
  amounts: { rupees: number; link: string | null }[];       // link only when prefill is on
  donate_href: "/donate"; tell_us_href: "/donate/tell-us" }
```

- `upi === null`: `full` renders nothing publicly (CMS preview: notice "Set the UPI ID in Site settings");
  `compact` renders the appeal and the `/donate` link only.
- `full`: heading, appeal, amounts (links or hints), pay controls (`touch:` only; generic link + hidden iOS list inside
  `data-enhance="upi"`), QR (open on non-touch, `<details>` on touch), UPI ID with copy (`data-enhance="copy"`), hint for
  phones without a UPI app, "I donated — tell us" link (`data-keep-utm`).
- `compact`: heading, appeal, generic pay link on touch (on iOS one button to `/donate` instead of the app list, slice 016 FR-015), "Ways to give" → `/donate`. No QR, no amounts.

## #25 `GoalProgressBlock` → `GoalProgress.tsx`

```ts
{ heading: string;
  goals: { title: string; description: string; target_paise: number; current_paise: number;
           percent: number; reached: boolean }[] }
```

## #9 `InstructorSpotlightBlock` → `InstructorSpotlight.tsx`

```ts
{ variant: "single" | "grid"; heading: string;
  instructors: { name: string; title: string; bio: string; photo: Rendition | null }[] }   // instructor_ref(full=True)
```
Empty list → renders nothing. `single` uses the first.

## #30 `LogoStripBlock` → `LogoStrip.tsx`

```ts
{ heading: string; logos: { image: Rendition; alt: string; url: string }[] }
```

## #35 `SupportersWallBlock` → `SupportersWall.tsx`

```ts
{ heading: string; entries: { name: string; message: string; month: string /* YYYY-MM */ }[] }
```
Empty → renders nothing. Never contains amounts, ids, UTM or verification data (allow-list test).

## Shell script handler `upi` (`components/shell/enhance-script.ts`)

On an element `[data-enhance="upi"]`: if iOS (`/iP(hone|od|ad)/` in UA, or `MacIntel` with `maxTouchPoints > 1`),
hide `[data-upi-generic]` and show `[data-upi-ios]`. On every `a[data-keep-utm]` in it, copy the current page's
`utm_source|utm_medium|utm_campaign` onto the link's query. Returns `true`. No API calls.
