# Contract: Web routes, components and strings (Slice 004)

## Routes
| Route | Rendering | Client JS on the route | Notes |
|---|---|---|---|
| `/[locale]/courses/[course]/[lesson]` (video kind) | ISR (existing, revalidate 300 + `cms` tag) | `VideoStage`, `MarkerList`, `TranscriptPanel` (route-local); `Player` + provider `import()`-ed on press | article lessons unchanged; masterclass courses → `permanentRedirect('/masterclass/{slug}')` |
| `/[locale]/courses/[course]` | ISR (existing) | none new (trailer = embed facade link) | masterclass → `permanentRedirect` |
| `/[locale]/masterclass/[course]` (new) | ISR, `generateStaticParams` → `[]` (builds without API) | same three components | hero player, chapters rail, notes, transcript, resources, instructors |
| `/embed/video/[token]?locale=` (new; outside `[locale]`, own minimal document, skipped by the locale proxy) | dynamic (query) | `Player` (loads on press inside the frame) | minimal layout, no shell; `frame-ancestors 'self'`; `robots: noindex` |

Home and the CMS catch-all route get **no** new client components (002 R16). Block 14 uses the existing
`video` enhance handler (iframe swap).

## Components (`apps/web/src/components/video/`)
| Component | Kind | Responsibility |
|---|---|---|
| `VideoPoster` | server | poster `<img>` (rendition srcset, eager + `fetchpriority=high` on lesson/masterclass), aspect-ratio box, play button with accessible name |
| `VideoStage` | client (route-local) | facade → dynamic `Player`; listens to `moc:video-seek`; sticky on mobile |
| `Player` | client (lazy chunk) | controls, keyboard map, menus (speed, quality, captions), marker ticks, scrub thumbnails, live region, preferences in `localStorage` (`moc.video.rate`, `.captions`, `.volume`), `?t=` start |
| `providers/hls.ts` | lazy | hls.js light or native HLS; `<track>` captions |
| `providers/youtube.ts` | lazy | IFrame API (nocookie), polling, error mapping |
| `CaptionOverlay` | client | VTT cues for the YouTube provider |
| `MarkerList` / `ChaptersRail` | server list + client highlight | buttons that dispatch `moc:video-seek`; `aria-current` on the current marker |
| `TranscriptPanel` | server list + client highlight/seek | timed cues as buttons with `mm:ss`; plain text as prose |
| `lib/video/time.ts` | shared | `parseStartTime('95' | '1m35s')`, `formatClock(sec, locale)` |
| `lib/video/vtt.ts` | shared | tiny WebVTT cue + `#xywh` parser (thumbnails, overlay) |

Interface `Provider` (TypeScript) as in research R6; both providers pass the same contract test suite
(`tests/unit/video/provider-contract.test.ts`, YouTube with an IFrame API stub).

## Keyboard map (player focused; ignored while typing in inputs)
`Space`/`K` play-pause · `J`/`L` −/+10 s · `←`/`→` −/+5 s · `↑`/`↓` volume ±10 % · `M` mute · `C` captions ·
`F` fullscreen · `<`/`>` speed step · `0`–`9` jump to 0–90 % · `?` shortcuts dialog · `Esc` closes menus.

## Accessibility
Controls are `<button>`s / `role="slider"` (seek, volume) with `aria-valuetext` ("4:12 of 30:34"); menus are
`menu`/`menuitemradio`; one polite live region announces play, pause, speed, captions and seek targets; focus
ring tokens; controls stay visible while focused; `prefers-reduced-motion` disables control fades; captions
styled with tokens and ≥ 4.5:1 contrast on a scrim.

## i18n namespaces (en + hi, `just i18n-check`)
- `video.*` (~45 keys): play, pause, mute, unmute, volume, seek, skipBack, skipForward, speed, speedValue,
  quality, qualityAuto, captions, captionsOff, fullscreen, exitFullscreen, pip, shortcuts (+ one key per shortcut),
  loading, buffering, unavailable, error, retry, chapters, markerAt, playFrom, nowPlaying, timeOf.
- `lesson.*` additions: notesTab, transcriptTab, resourcesTab, curriculumTab, transcriptFallback,
  videoProcessing (preview only), watchTime.
- `masterclass.*` (~10 keys): chapters, notes, transcript, aboutInstructor, facts.
- `course.watchTrailer`.
Client components receive only `video.*` (+ their route labels as props); `LocaleDocument` namespaces are
unchanged (player strings are passed to route-local components, not the shell).

## Performance budgets
- Home first-load JS unchanged (CI gate). No new shell code.
- Lesson/masterclass initial client JS added ≤ 6 KB gz (stage + lists); `Player` chunk ≤ 15 KB gz; hls.js light
  loaded only for the HLS provider on press. LCP element = poster (lesson/masterclass) with reserved aspect ratio,
  CLS ≤ 0.1; Lighthouse advisory URLs: seeded video lesson and masterclass (en).
