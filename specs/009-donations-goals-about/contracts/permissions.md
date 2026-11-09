# Contract: Permissions (Slice 009)

| Action | Super Admin | Admin | Content Editor | Reviewer | Others / Visitor |
|---|---|---|---|---|---|
| Edit UPI settings (Site settings) | ✅ | ✅ | — | — | — |
| Add/edit blocks 9, 24, 25, 30, 35 on pages; edit DonatePage / About | ✅ publish | ✅ publish | ✅ submit | review/publish | — |
| Submit a donation report | ✅ | ✅ | ✅ | ✅ | ✅ (throttled) |
| See "Donations" menu, list, filter | ✅ | ✅ | 403 / no menu | 403 / no menu | — |
| Mark verified, correct amount, approve/remove from wall, delete | ✅ | ✅ | — | — | — |

- `/cms-admin/` keeps the staff policy (staff + TOTP + MFA this session).
- `donations.review_donationintent` (custom) + `change`/`delete` granted to Admin by data migration; every change is in
  the audit log (`django-auditlog`), visible to Admins.
- Public responses never include a report's amount, id, UTM, verification fields or anything about a user.
