# Data model: Layout tools for editors (Slice 018a)

One new table (`cms_savedblock`) and new StreamField block shapes. Block shapes live in StreamField JSON, so they need no
schema migration; a data migration sets the saved block's permissions and workflow.

## SavedBlock (snippet, `cms.SavedBlock`)

Mixins: `WorkflowMixin, DraftStateMixin, LockableMixin, RevisionMixin, PreviewableMixin, TranslatableMixin`.

| Field | Type | Rules |
|---|---|---|
| `name` | char 120 | required; the chooser label ("Enrol at Shreeji Tutorials banner"); translatable |
| `purpose` | text 300, blank | internal note shown in the listing; not sent to the site; synchronised (not translated) |
| `content` | StreamField(`SavedContentBlock`) | exactly one block (`min_num=1, max_num=1`); translatable text inside |
| `locale`, `translation_key` | (TranslatableMixin) | placements store the default-locale pk; the API resolves by key |
| `live`, `has_unpublished_changes`, `latest_revision`, `live_revision`, `first_published_at`, `last_published_at` | (DraftStateMixin/RevisionMixin) | only the live version renders publicly |
| `locked`, `locked_by`, `locked_at` | (LockableMixin) | required by workflows |

Constraints: unique (`translation_key`, `locale`) (TranslatableMixin). Ordering: `name`.

State transitions: draft → (submit) in review → (approve) live; live → edit → draft changes in review → live;
live → unpublish → not rendered; delete → placements render nothing. Each transition schedules the site refresh (R4).

Permissions (data migration): Super Admin, Admin: add/change/delete/publish/lock/view · Content Editor: add/change/view
· Reviewer: change/publish/view · Writer: view. Workflow: "Review before publishing" on the content type.

## Block shapes (StreamField)

### `section` (#38) · `SectionBlock` / `ArticleSectionBlock`
| Child | Type | Rules |
|---|---|---|
| `heading` | struct: `eyebrow`, `title`, `subtitle` (all optional, `default=""`), `align` start/center | all empty = no heading; `title` is an `h2` |
| `layout` | choice `1` · `1-1` · `2-1` · `1-2` · `1-1-1` · `1-1-1-1` | default `1-1` |
| `align` | choice `start` · `center` · `end` | vertical alignment; default `start` |
| `background` | `ImageBlock(optional=True, widths=(800, 1200, 1600, 2400))` | alt or decorative, as every image |
| `columns` | ListBlock of `{blocks: SectionContentBlock}` (article: `ArticleSectionContentBlock`) | 1–4 items; more items than the layout's column count → validation error; fewer → the missing columns are empty |
| `options` | shared options | theme, spacing, width apply to the band; nested blocks' own options keep only anchor and visibility |

Validation (`clean`): column count ≤ layout count; no `saved_block` placement whose saved block (live or latest) holds a
`section` (error names the saved block).

### `saved_block` (#39 placement)
`SnippetChooserBlock("cms.SavedBlock")`, allowed in `PageBodyBlock`, `ArticleBodyBlock`, `SectionContentBlock`,
`ArticleSectionContentBlock`. Never in `SavedContentBlock`, lessons or course "about". Has no API shape of its own (R1).

### `SavedContentBlock` (what a saved block may hold)
`PageBodyBlock` children minus `hero`, `announcement`, `continue_learning`, `saved_block`; includes `section`,
`button_row`, `columns`.

### `button_row` (#40) · `ButtonRowBlock`
| Child | Type | Rules |
|---|---|---|
| `buttons` | ListBlock(`CtaBlock(optional=False)`) | 1–3 |
| `align` | choice `start` · `center` · `end` | default `start` |
| `options` | shared options | |

### `CtaBlock` (shared button, component `Cta`), changed
| Child | Before | After |
|---|---|---|
| `link` | `LinkBlock` | unchanged (page · URL · WhatsApp · Call) |
| `style` | `primary` · `secondary` | `solid` · `outline` · `ghost` · `link` (default `solid`) |
| `size` | — | `sm` · `md` · `lg` (default `lg`) |
| `icon` | — | `""` or one of `BUTTON_ICONS` (default `""`) |

Legacy read mapping (R8): `primary` → `solid`/`lg`/`arrow-right`; `secondary` → `outline`/`lg`/`""`.
Used by: Hero (`primary_cta`, `secondary_cta`), CTA banner (`buttons`), Image + text (`cta`), Button row.

### `card_style` (new child on grid blocks)
Choice `plain` · `outlined` · `elevated` (default `elevated` = today's look) on `feature_grid`, `testimonials`,
`instructor_spotlight` (applies to `grid`), `goal_progress`, `supporters_wall`. Stored values without it read as the
default.

## Streams after this slice
| Stream | Gains |
|---|---|
| `PageBodyBlock` | `section`, `saved_block`, `button_row` |
| `ArticleBodyBlock` | `section` (article variant), `saved_block`, `button_row` |
| `ColumnContentBlock` (#33) | `button_row` |
| `LessonBodyBlock`, `CourseAboutBlock` | nothing (FR-028) |
