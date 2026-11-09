# Data Model: Donations + Goals/About (Slice 009)

## SiteSettings (existing, `cms.SiteSettings`) — new fields

| Field | Type | Rules |
|---|---|---|
| `upi_vpa` | existing | `name@bank` validator (slice 002) |
| `upi_payee_name` | Char(60), blank | shown in UPI apps as the payee (`pn`); falls back to "Malay Online Classes" when blank |
| `upi_note` | Char(50), blank, default "Donation to Malay Online Classes" | `tn`; ASCII letters, digits, spaces and `.,-` only (some apps reject other characters) |
| `upi_prefill_amounts` | Boolean, default False | clarification 1 |

Panel "Donations (UPI)" groups the four fields. Editable by Super Admin and Admin only (existing settings permission).
Changes to the four fields are recorded by `django-auditlog` (actor, old and new value).
Saving schedules web revalidation (existing `CHROME_MODELS` signal).

## DonatePage (new, `donations.DonatePage`)

Wagtail page, `BasePage` fields (title, `body` StreamField with the page block library, SEO fields). `parent_page_types =
["cms.HomePage"]`, `subpage_types = []`, `max_count_per_parent = 1`, slug forced to `donate` (form validation; the
reserved-slug check exempts this type). Translatable (Hindi translation via wagtail-localize like other pages).

## DonationIntent (new, `donations.DonationIntent`)

| Field | Type | Rules |
|---|---|---|
| `id` | BigAutoField | |
| `amount_paise` | PositiveInteger, null | 100 … 100,000,000 (₹1 … ₹10,00,000); input in rupees with ≤ 2 decimals |
| `name` | Char(60), blank | stripped; control characters removed |
| `message` | Char(280), blank | stripped; plain text |
| `show_on_wall` | Boolean, default False | the Donor's choice |
| `utm_source` / `utm_medium` / `utm_campaign` | Char(100), blank | from the form page query |
| `flagged` | Boolean, default False | set at creation: URL-like token or blocked word in name/message |
| `verified_at` / `verified_by` | DateTime null / FK User null (SET_NULL) | set by "Mark verified" |
| `wall_approved_at` / `wall_approved_by` | DateTime null / FK User null (SET_NULL) | set by "Approve for wall", cleared by "Remove from wall" |
| `created_at` / `updated_at` | DateTime | auto |

- No user, email, phone, IP or user agent (FR-015). No `created_by` (anonymous rows; see plan Complexity Tracking).
- Index: `(wall_approved_at)` partial where not null (wall query); `(-created_at)` for the admin list.
- Permission: custom `review_donationintent` ("Can review donation reports"), granted to the Admin group by migration.
- Audit: `auditlog.register(DonationIntent, include_fields=["amount_paise", "verified_at", "wall_approved_at"])`, plus
  deletes.

### Rules and states (in `donations.services`)

```text
created ──Mark verified──▶ verified            (any time; idempotent; may also correct amount_paise)
created/verified ──Approve for wall──▶ on wall   only if show_on_wall and name != ""
on wall ──Remove from wall──▶ not on wall
```
`on_wall(intent) = show_on_wall and name and wall_approved_at is not None`. Verification and wall approval are
independent (an Admin may thank a donor publicly before the bank statement arrives). Approve/remove/delete of an
on-wall change schedules web revalidation.

## Blocks (StreamField values; contracts/blocks.md has API shapes)

| # | Block | Stored value |
|---|---|---|
| 9 | `InstructorSpotlightBlock` | `variant` single\|grid, `source` chosen\|all, `instructors[]` (Instructor ids, ≤ 12), `heading` |
| 11 | `TimelineBlock` | unchanged (slice 002) |
| 24 | `UpiDonationBlock` | `variant` full\|compact, `heading`, `appeal` (text ≤ 300), `amounts[]` (int rupees, 0–6, each 1–100000) |
| 25 | `GoalProgressBlock` | `heading`, `goals[]` (1–4) of `{title ≤ 80, description ≤ 200, target ≥ 1, current ≥ 0}` (rupees) |
| 30 | `LogoStripBlock` | `heading`, `logos[]` (2–24) of `{image, alt (required ≤ 120), url (optional)}` |
| 35 | `SupportersWallBlock` | `heading`, `limit` 6–60 (default 24) |

All add the shared options (`LibraryBlock`). Optional text uses `default=""` (wagtail-localize).
