# Contract: workspace screens (Slice 019)

Staff screens are English. The staff 2FA policy guards all of `/cms-admin/` (unchanged).

## Reports → Learners (exists) — `workspace.view_learners` (Super Admin, Admin; unchanged)
GET parameters, all combinable with today's `q` (name/email) and `role`:

| Parameter | Values | Meaning |
|---|---|---|
| `phone` | `given` · `missing` | Account has / has no phone |
| `a_<question key>` (choice kinds) | a choice key, or `given` / `missing` | Answer holds that choice / any answer / none |
| `a_<question key>` (text kinds) | `given` · `missing` | |
| `t_<question key>` (text kinds) | text | Answer contains it (case-insensitive) |
| `export` | `csv` | Download the filtered list (audited `report_exported`, detail: the filter string) |

Hidden answers (their `shown_if` not met) count as missing. Archived questions are not offered as filters.
The list shows the matching count. CSV columns: name, email, phone, joined, last active, roles, then one column per
question (archived included) with the answer's English words, `; `-joined for several choices.

## Learner page (exists)
Adds phone, bio and a "Profile" list (question → answer; archived marked). Still no progress. Look-up audited as
today (`learner_viewed`).

## Settings → Profile questions (new) — Super Admin, Admin
List (search by wording, filter archived), add, edit (en/hi wording and hints, kind on create only, choices inline
with order and archived, "shown only when"), reorder. No delete. Each save: Wagtail log entry + auditlog.
