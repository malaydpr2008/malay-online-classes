# Data Model: Site-wide Visual Refresh (Slice 016a)

No database, API or CMS model changes. The "entities" of this slice are design artefacts in `apps/web`.

## Design foundation (`src/styles/tokens.css`)

Raw values are `--moc-*` hex variables per palette; Tailwind names map to them in `@theme inline` (unchanged pattern).

| Group | Existing | Added in 016a (R3) | Palettes |
|---|---|---|---|
| Surfaces | bg, surface, surface-2, border | border-strong, overlay, skeleton | light, dark, block-brand, block-dark |
| Text | text, text-muted | — | all four |
| Brand | primary, on-primary, accent, on-accent, accent-soft | — (shades may be refined) | all four |
| Status | success, warning, danger, focus | success-soft, warning-soft, danger-soft, info, info-soft, ring | all four |
| Code, video | unchanged | — | light, dark / always dark |
| Radius | sm 8, md 12, lg 16, xl 24 | full (badges, avatars) | — |
| Shadow | sm, md, lg | xs, card-hover | — |
| Type | fluid xs–5xl, Inter + Devanagari | heading weight and tracking tokens | — |
| Motion | fast 150, base 200, slow 250, ease | shimmer duration (0 under reduced motion) | — |

**Rules:** every text/control pair added is listed in `tokens-contrast.test.ts` (AA: 4.5:1 text, 3:1 UI and large
text) for each palette it appears in. Token names never change after US1 approval; only values are tuned.

## Kit component

Fields: name · kind (`static` = server-rendered, usable in blocks and shell; `interactive` = needs a client island) ·
variants · sizes · states (default, hover, focus-visible, active, disabled, invalid, loading) · a11y contract ·
preview section on `/dev/ui`. Full list and APIs in [contracts/ui-kit.md](contracts/ui-kit.md).

## Page surface and review record

| Field | Meaning |
|---|---|
| route | public path (also `/hi/...`) |
| group | `home-shell`, `learning`, `engage`, `account`, `states` ([contracts/review.md](contracts/review.md)) |
| fixture | seed or account needed to render it (e.g. `algebra-basics`, signed-in learner) |
| review | `/ui-review` result per language × theme, recorded in `validation.md` |
| a11y | axe result per language × theme (`ui-a11y.spec.ts`) |

State transitions: route `pending` → `restyled` (story commit) → `reviewed` (`/ui-review` pass recorded) →
`owner-seen` (group screenshots sent, no objection or changes made).
