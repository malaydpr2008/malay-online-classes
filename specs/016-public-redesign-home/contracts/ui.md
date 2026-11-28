# Contract: Shell and page UI changes (Slice 016)

Every item here is a server component or server-computed data; no file under `components/shell/` that starts with
`"use client"` changes (research R6, R11).

## Header and phone Menu

- Labels come from the CMS header menu (`NavigationMenu`), seeded: Courses · Answers · Shreeji Tutorials (page link to
  `InstitutePage`) · Donate. Hindi labels from the Hindi menu translation.
- `SiteShell` passes the Menu its items reordered: items whose href is `/institute` or `/donate` first (in that order),
  then the rest in menu order. The header keeps menu order. The bottom tab bar is unchanged.
- `config/nav.ts` `PRIMARY_NAV` (fallback without a CMS menu) drops `/institute`.
- Messages: `nav.institute` → "Shreeji Tutorials" / "श्रीजी ट्यूटोरियल्स" (fallback label; kept for slice 017's links).

## Footer: partner institute contact

Shown when `chrome.institute` is not null, as its own group beside the site's contact:

```
Our partner institute            हमारा सहयोगी संस्थान
Shreeji Tutorials                श्रीजी ट्यूटोरियल्स
BM70, Brahmsthali, …             (Hindi address when translated)
10 am – 8 pm · Mon–Sat           सुबह 10 बजे – रात 8 बजे · सोम–शनि
WhatsApp · +91 94687 39118       (links: whatsapp_href, tel:)
```

Each line only when its value is set. Messages: `footer.partnerInstitute`, `footer.whatsapp`, `footer.call`.

## Hours formatter (`lib/hours.ts`, server only)

`formatHours({opens, closes, days}, locale) → string`:
- times via `Intl.DateTimeFormat(locale-IN, {hour: "numeric", minute: "2-digit" when not :00})`;
- days via `Intl.DateTimeFormat(locale-IN, {weekday: "short"})`; consecutive ISO days collapse to "Mon–Sat"; gaps
  give lists ("Mon–Wed, Fri"); all seven give the "every day" message; `[]` gives times only.
- Vitest covers en and hi, ranges, gaps, all days, empty days, a closing time with minutes.

## Last lesson: support line

On a lesson page with no next lesson (`next === null`), one server-rendered line under the lesson content:
"Liked this course? Support free classes" → `/donate` (`Link` from `@/i18n/navigation`, `prefetch={false}`).
Messages: `donate.supportLine.text`, `donate.supportLine.cta`. Course and masterclass pages keep slice 009's
`SupportCard`.

## Strings (en / hi)

| Key | English | Hindi |
|---|---|---|
| `nav.institute` | Shreeji Tutorials | श्रीजी ट्यूटोरियल्स |
| `footer.partnerInstitute` | Our partner institute | हमारा सहयोगी संस्थान |
| `footer.whatsapp` | WhatsApp | WhatsApp |
| `footer.call` | Call | कॉल करें |
| `footer.everyDay` | Every day | हर दिन |
| `donate.supportLine.text` | Liked this course? | कोर्स पसंद आया? |
| `donate.supportLine.cta` | Support free classes | मुफ़्त कक्षाओं का साथ दें |

Footer and lesson pages are server components; these keys need no change to the client namespaces in
`LocaleDocument.tsx`.
