# Data model: Vidya Setu opens (Slice 024)

New app `setu`, migration `0001`. Nothing in other apps points here.

**SetuSettings** (one row, audited): `open_to_members` (false).

**Institute** (audited: status): `slug` (≤ 60, unique) · `kind` (`coaching`, `school`, `college`) · `name` (≤ 120) · `city`
(≤ 80) · `address` (≤ 300) · `phone` (E.164) · `teaches` (≤ 500) · `status` · `reason` (≤ 500: why declined or paused) ·
`applied_by` (SET_NULL; becomes the first head's `Person` when it is approved) · `applied_at` · `decided_at` · `decided_by` (SET_NULL) · `created_at`, `updated_at`.

```
waiting ──▶ approved ⇄ paused
   ▲  └───▶ declined
   └── corrected ──┘
```
At most one `waiting` institute per `applied_by` (partial unique). Permission `run_setu` (no role has it).

**Paper**: `institute` (one-to-one, CASCADE) · `content` (bytes ≤ 5 MB) · `kind` (`image/jpeg`, `application/pdf`) ·
`created_at`.

**Person**: `institute` · `user` (both CASCADE) · `roles` (array of `head`, `front_desk`, `page_manager`, `teacher`; never
empty) · `created_at`. Unique (institute, user).

**Invite**: `institute` (CASCADE) · `name` (≤ 80: for the head's list) · `roles` · `digest` (SHA-256 of the token, unique)
· `expires_at` · `made_by` (SET_NULL) · `created_at`. Deleted when used, taken back, or expired.

**StepCode**: `user` (one-to-one, CASCADE) · `digest` (HMAC) · `expires_at` · `tries`.

**Record** (append-only): `institute` (CASCADE) · `action` · `actor` (SET_NULL) · `subject` (SET_NULL: the person it was done
to) · `detail` (JSON: roles, names of changed fields, the reason; never a phone, address or email) · `created_at`.
Actions: `applied`, `corrected`, `approved`, `declined`, `paused`, `resumed`, `renamed`, `invited`, `invite_withdrawn`, `joined`,
`roles_changed`, `removed`, `left`, `details_changed`, `head_link`.

**Tenant rows** (R1): Paper, Person, Invite, Record. Their manager has `of(institute)`.

**Session**: `setu_step = {"user": id, "until": epoch}`.

**Beat**: `setu.purge`, daily: papers 90 days after the decision, declined institutes after 90 days, expired invites and codes.

**Export** (`format_version` 9): `institutes`: name, status, roles, since, applied by me (the application's fields).
