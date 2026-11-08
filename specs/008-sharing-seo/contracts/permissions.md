# Contract: Permissions (Slice 008)

| Capability | Visitor | Learner | Content Editor / Reviewer / Instructor | Admin | Super Admin |
|---|---|---|---|---|---|
| Share a content page, record a share event | ✅ | ✅ | ✅ | ✅ | ✅ |
| Read preview cards, robots, sitemaps | ✅ | ✅ | ✅ | ✅ | ✅ |
| See the Shares report in `/cms-admin/` (`sharing.view_shareevent`) | — | — | — | ✅ | ✅ |
| Edit or delete share events | — | — | — | — | — (append-only) |

The report follows the CMS admin staff policy (staff + TOTP + MFA this session, `cms.admin_policy`).
