# Data model: Workspace comfort (Slice 018c)

No new table. Everything below is either code (templates, registries) or derived from existing rows.

## Page template (code, `cms/starters.py`)

| Field | Notes |
|---|---|
| key | `about` · `contact` · `subject` · `campaign` (`""` = empty page) |
| label | "About", "Contact", "Subject landing", "Campaign / landing" |
| body(language) | raw StreamField list for `PageBodyBlock`; `TEXTS[en|hi]` placeholders, same keys |

Rules: applied once, on create, only to an empty body (FR-002); must pass `PageBodyBlock().clean()` (FR-003, R2).

## Hindi to update item (derived, `workspace/hindi.py`)

| Field | Source |
|---|---|
| kind | `page` or `saved_block` |
| hindi | the Hindi `Page` (specific) or `SavedBlock` |
| english | same `translation_key`, English locale, `live=True` |
| english_changed_at | latest `wagtail.publish` log entry **with a user** on the English item |
| hindi_updated_at | max(Hindi `last_published_at`, latest `workspace.hindi_up_to_date` log entry on the Hindi item); never published and never marked → its `wagtail.create` log entry (none → always behind) |

Counted when `english_changed_at > hindi_updated_at` (FR-009, FR-012). Visible to holders of
`workspace.update_hindi`, rows limited to Hindi pages with `change` permission and Saved blocks with
`cms.change_savedblock`.

**Transitions:** English published by a person → listed · Hindi published, or marked Up to date → not listed · English
published by a person again → listed. English unpublished or deleted, Hindi deleted → not listed.

## Up to date mark (log entry)

`PageLogEntry` / `ModelLogEntry`, action `workspace.hindi_up_to_date` (label "Marked up to date with English"),
`user` = who, `timestamp` = when, on the Hindi item; plus `accounts.audit.record("hindi_marked", actor=user,
label="page 123" | "saved block 7")`.

## Permission

`workspace.update_hindi` on `workspace.Access` ("Can see and mark Hindi to update"); granted to Admin and Content
Editor (migration `0003`); Super Admins have it as superusers.

## Quick action (code, `workspace/quick_actions.py`)

| Field | Notes |
|---|---|
| key, label, icon, order | e.g. `article-en` "New article (English)" |
| url(request) | the form's URL, or `None` when the person may not use it or its parent doesn't exist |

Registered: `article-en`, `article-hi` (blog), `page` (cms), `course` (courses), `video-upload`, `video-youtube`
(videos).
