# Contract: admin (server-rendered, `/cms-admin/`)

No public API or OpenAPI change (`just gen-client` produces no diff).

## New standard page

`GET/POST /cms-admin/pages/add/cms/standardpage/<parent_id>/`: adds the field `start_from`
(`""` | `about` | `contact` | `subject` | `campaign`, label "Start from", help "Fills an empty page with a starting
layout you can change freely"). Absent on `pages/<id>/edit/`.

## Snippet lists

Every snippet list accepts `q` (part of the name, case-insensitive). Filters:

| List | Params |
|---|---|
| Announcements | `when` = `now` · `scheduled` · `ended`; `level` |
| Saved blocks | `purpose` |
| Translatable lists | `locale` (Wagtail's own) |

## Hindi to update

| Method · path | Who | Answer |
|---|---|---|
| `GET /cms-admin/reports/hindi/` | `workspace.update_hindi` | list, newest English change first, 50 per page; columns: title, type, English published (by whom), Hindi last updated, actions *Edit Hindi*, *View English*, *Up to date* |
| `POST /cms-admin/reports/hindi/<kind>/<id>/up-to-date/` | same + `change` on that Hindi item | logs the mark (Wagtail log entry), redirect to the list with "Marked up to date"; 404 for an item not on this person's list |

Others: Wagtail's permission-denied redirect (as the 015 report pages). Attention kind `hindi`, label "Hindi to
update", icon `globe`, order 30, links to the list.

## Dashboard quick actions

`QuickActionsPanel` first on the dashboard (before Getting started). Buttons, in order, each only when its `url`
is not `None`:

| Label | Target | Shown when |
|---|---|---|
| New article (English) | `blog_new_article en` | English blog exists, `can_add_subpage()` |
| New article (Hindi) | `blog_new_article hi` | Hindi blog exists, `can_add_subpage()` |
| New page | `pages:add cms standardpage <English home>` | English home exists, `can_add_subpage()` |
| New course | `pages:add courses coursepage <English courses index>` | index exists, `can_add_subpage()` |
| Upload video | videos `add` | video `add` permission |
| Add YouTube video | videos `youtube` | video `add` permission |

Expected per role, from the seeded grants (`docs/04-roles-permissions.md`; `test_quick_actions.py` pins them):

| Role | Shown |
|---|---|
| Super Admin, Admin | all six |
| Content Editor | all six (pages and blog `add`, videos `add`) |
| Reviewer | none (pages `change`/`publish` only, videos `view`): the panel renders nothing |
| Writer | New article (English), New article (Hindi) |
| Instructor, institute roles | no admin access (dashboard refused as today) |
