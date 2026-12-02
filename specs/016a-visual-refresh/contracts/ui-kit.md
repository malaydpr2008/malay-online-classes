# Contract: the component kit (Slice 016a)

Location `apps/web/src/components/ui/`. Rules from ADR-0015 and research R1–R2, R5, R10–R12.

## Rules (all components)

1. **Tokens only.** Classes use token utilities (`bg-surface`, `text-muted`, `border-border`, `ring-ring`,
   `rounded-lg`, `shadow-sm`…). No colour literal, palette class or arbitrary colour (guard R4).
2. **Static by default.** Files directly in `ui/` have no `"use client"` and no hooks; they render the same on the
   server and inside client islands. `ui/client/` is reserved for Radix-based pieces (none planned) and is never
   imported by `src/blocks/**` or `src/components/shell/**` (ESLint).
3. **No runtime dependency.** Only `react`, `lucide-react` icons passed in by the caller, and `ui/cn.ts`
   (`cn(...parts: (string | false | null | undefined)[]) => string`).
4. **API shape.** `variant` and `size` props select from plain objects; `className` is appended for layout only
   (margin, width, grid/flex placement); never for colour, radius or type. A `*Classes()` helper is exported where a
   non-`<button>` element needs the look (e.g. `buttonClasses()` for `Link`).
5. **Accessibility.** Focus uses the site-wide `:focus-visible` outline in `globals.css` (follows block themes), so
   components add no ring classes; touch targets
   ≥ 44 px for `md` and up (`sm` only in dense desktop tables, with a 44 px hit area); disabled uses `disabled`/
   `aria-disabled`; icon-only controls require `label` (rendered as `aria-label`); motion uses duration tokens.
6. **Hindi.** No fixed heights on text containers; labels and buttons wrap (`whitespace-normal` allowed via size
   `wrap`); `:lang(hi)` line heights apply to every kit text size.
7. Every component appears on `/dev/ui` in every variant and state (guard R5).

## Components

| Component | Kind | Variants / sizes | Notes |
|---|---|---|---|
| `Button`, `buttonClasses()` | static | `primary`, `accent`, `outline`, `ghost`, `link`, `danger`; `sm`, `md`, `lg`, `icon` | replaces today's `button.tsx` with the same exports (FR-008); `loading` shows a spinner and sets `aria-busy` |
| `Card` (+ `CardHeader`, `CardBody`, `CardFooter`, `CardMedia`) | static | `default`, `interactive` (hover shadow, whole-card link pattern), `muted` | radius lg, `shadow-sm`; `CardMedia` keeps a 16:9 ratio box |
| `Badge` | static | `neutral`, `accent`, `success`, `warning`, `danger`, `info`, `outline` | `rounded-full`, text-xs |
| `Alert` | static | `info`, `success`, `warning`, `danger` | `role="status"` or `role="alert"` (danger); optional title, icon, action |
| `Field` (+ `Label`, `Help`, `ErrorText`) | static | — | wires `id`, `aria-describedby`, `aria-invalid`; required/optional marker from `ui` strings |
| `Input`, `Textarea`, `Select` | static | `md`, `lg` | native elements, 44 px min height, invalid style from `aria-invalid` |
| `Checkbox`, `Radio`, `Switch` | static | — | native inputs styled with `appearance-none`; `Switch` is a checkbox with `role="switch"` |
| `Tabs` | static | `underline`, `pill` | server markup with `data-enhance="tabs"` (shell script handler, existing) |
| `Table` | static | `default`, `compact` | responsive wrapper with horizontal scroll and a caption |
| `Progress` | static | `bar`, `ring` | `role="progressbar"` + `aria-valuenow`; ring matches today's progress ring |
| `Skeleton` | static | `text`, `block`, `circle`, `card` | `bg-skeleton`, shimmer off under reduced motion, `aria-hidden`; the list wrapper sets `aria-busy` |
| `EmptyState` | static | — | illustration + title + sentence + optional action (button or link) |
| `SectionHeading` | static | `h2`, `h3`; optional eyebrow, description, action link | the one section header used by blocks and pages |
| `Separator` | static | horizontal, vertical | `role="separator"` only when meaningful |
| `Avatar` | static | `sm`, `md`, `lg` | initials fallback; never renders an email |
| `Dialog` (+ `DialogHeader`, `DialogBody`, `DialogFooter`) | static markup | `center`, `sheet` (phone full-screen / bottom) | native `<dialog>`; opening/closing stays with the existing owners (search, report dialog, menu sheet) |
| `Popover` | static markup | — | HTML `popover` attribute; positioning by CSS anchor or the existing shell code |
| illustrations: `LearningArt`, `SearchArt`, `QuestionsArt`, `DiscussionArt`, `BookmarksArt`, `NotFoundArt`, `ErrorArt` | static | — | inline SVG, `currentColor` + one accent token, `aria-hidden`, ≤ 2 KB each |

Domain compositions built on the kit (not in `ui/`): `components/courses/CourseCard.tsx` (the only course card),
form layouts in `components/auth` and `components/account`, block layouts in `src/blocks`.

## Strings

> **Converged (T057):** pages reuse their own namespaces (`learning.empty.*`, `catalog.empty*`, `search.empty`, `qa.noSuggestions`); only the keys `/dev/ui` reads remain: `ui.{close,required,optional}`, `empty.learning.*`, `empty.search.{title,body}`. `error` was removed with `error.tsx` (R9).

| Namespace | Keys (en; hi required for each) |
|---|---|
| `ui` | `close`, `loading`, `required`, `optional`, `clearFilters`, `showMore`, `previous`, `next`, `menu` |
| `empty` | `learning.{title,body,action}`, `bookmarks.*`, `questions.*`, `discussion.*`, `search.*`, `catalogFilters.*` |
| `notFound` | `title`, `body`, `home`, `courses` |
| `error` | `title`, `body`, `retry`, `home` |
| `devUi` | section headings (`colours`, `type`, `spacing`, `radius`, `shadows`, `components`, `illustrations`) |

Client islands receive kit labels as props (existing pattern), so `ui` joins `LocaleDocument.tsx`'s client
namespaces only if an island needs `useTranslations("ui")` directly.
