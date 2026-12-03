# Contract: Blocks (Slice 017)

Both blocks are server components built from the kit, with no client code; `/dev/blocks` shows every variant × theme.
Scaffold with `/new-cms-block`.

## #28 Contact & map (`contact_map`, pages only)

Admin fields: `heading` (default ""), `show_hours` (default true), `show_directions` (default true), common options.

API value:
```ts
{ heading: string; show_hours: boolean; show_directions: boolean; institute: Institute | null }
```

Renders (`blocks/ContactMap.tsx`), `institute === null` → nothing:
- `SectionHeading` (heading, or the localised "Visit us" when empty) · the institute's name.
- Address (an `<address>` element) · hours line (server-formatted by `@/lib/hours`, as the footer) when `show_hours`.
- Buttons (kit): "WhatsApp us" (primary, `whatsapp_href`), "Call" (outline, `tel_href`), "Get directions" (outline,
  `directions_href`, `target=_blank rel="noopener"`, visually hidden "(opens in a new tab)") when `show_directions`.
  A button whose href is null is left out. Buttons wrap to full width under 400 px; targets ≥ 44 px.
- No iframe, no image from a map service (SC-004; a unit test asserts no `<iframe>` and no third-party `src`).

## #36 Institute gallery (`institute_gallery`, pages only)

Admin fields: `heading` (default ""), `count` (3–12, default 6), common options.

API value:
```ts
InstituteGallery = {
  heading: string;
  collections: Array<
    | { kind: "photos"; items: { image: Image; caption: string }[] }
    | { kind: "work"; items: { image: Image; caption: string; program: string | null; program_label: string | null }[] }
    | { kind: "films"; items: VideoBlock[] }             // block #14's value
  >;                                                      // non-empty collections only, this order
  programs: { key: string; label: string; count: number }[];  // programs in the shown work; [] if fewer than 2
  gallery_href: string | null;                            // live gallery page path; null on the gallery page itself
}
```

`collections: []` (gallery page not live, or empty) → nothing renders, including the heading.

Renders (`blocks/InstituteGallery.tsx`):
- Heading (default localised "Gallery"; none on the gallery page itself, whose title already says it).
- ≥ 2 collections: block #21's tab markup (`data-enhance="tabs"`), tab titles "Institute", "Student work", "Films by
  Malay Dixit"; 1 collection: its title as a sub-heading, no tab list. Without JS the panels stack with titles.
- Photos and work: CSS grid of kit cards, `next/image`-equivalent renditions from the API (`srcset`, `sizes`), lazy,
  fixed aspect ratio (no CLS); captions under images; native-popover lightbox as block #13.
- Work with `programs.length ≥ 2`: `fieldset` + `legend` "Filter by program", kit `Radio`s "All (n)" and each
  "Label (n)"; `data-program` on items; CSS `:has()` rules in `globals.css` hide non-matching items.
- Films: block #14's facade (`data-enhance="video"`), poster + title, nothing loads before a tap.
- "See full gallery" (kit outline button, `Link` with `prefetch={false}`) when `gallery_href`.

## LinkBlock (exists)

New boolean `call` ("Call the partner institute"), mutually exclusive with page / URL / WhatsApp.

## Messages (en / hi), as built

`blocks.contactMap`: `visitUs` Visit us / हमसे मिलें · `whatsapp` WhatsApp us / WhatsApp पर संदेश भेजें · `call` Call /
कॉल करें · `directions` Get directions / रास्ता देखें · `newTab` (opens in a new tab) / (नए टैब में खुलता है) · `address`
Address / पता · `hours` Opening hours / खुलने का समय (the line itself uses the footer's formatter).
`blocks.instituteGallery`: `heading` Gallery / गैलरी · `tabs` · `photos` Institute / संस्थान · `work` Student work /
विद्यार्थियों का काम · `films` Films by Malay Dixit / मलय दीक्षित की फ़िल्में · `filter` Filter by program / कोर्स के अनुसार
देखें · `all` All / सभी · `fullGallery` See full gallery / पूरी गैलरी देखें.
`institute.fab`: WhatsApp Shreeji Tutorials / श्रीजी ट्यूटोरियल्स को WhatsApp करें.
