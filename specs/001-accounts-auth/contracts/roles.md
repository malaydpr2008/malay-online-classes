# Contract: Roles, staff status and admin access

## Seeded groups (data migration `accounts/0003_seed_roles`, idempotent)
| Group | Staff? | Maps to | Permissions in this slice |
|---|---|---|---|
| Super Admin | yes | `is_superuser=True` | everything |
| Admin | yes | — | `accounts.view/add/change_user`, `auth.view_group`, view `AuthEvent`, `ConsentRecord`, auditlog entries; assign roles except Super Admin |
| Content Editor | yes | — | none yet (CMS permissions added in slice 002/003) |
| Reviewer | yes | — | none yet |
| Instructor | yes | — | none yet |
| Front Desk | yes | — | none yet (slice 011) |
| Accountant | yes | — | none yet (slice 012) |
| Teacher | yes | — | none yet (slice 013) |
| Student | **no** | — | none (portal access in slice 013) |

"Learner" is not a group; it means any authenticated, active user.

## Invariants (enforced in code and tested)
1. `is_staff == (is_superuser or user holds any group except "Student")`, kept in sync on group add, remove or clear.
2. Holding `Super Admin` ⇔ `is_superuser=True`. Only a superuser may add or remove the `Super Admin` group (admin form validation **and** a `can_assign(actor, group)` service check). Each change is audited (`role_granted` / `role_revoked`).
3. The last active superuser cannot remove their own Super Admin role.
4. Staff with any role cannot self-delete (HTTP 409).

## Admin access policy (`accounts.policy.staff_admin_allowed(request)`)
Every `/admin/*` request passes only if **all** of these hold:
- `user.is_authenticated and user.is_active and user.is_staff`;
- the user has an active TOTP authenticator;
- the current session authenticated with MFA (`"mfa"` in allauth's session authentication methods).

Otherwise:
- **anonymous** → `302 /auth/login?next=/admin/...`
- **staff without TOTP** → `302 /me/security?setup=2fa&next=/admin/...`
- **staff with TOTP but no MFA in this session** → `302 /auth/login?reauth=mfa&next=...`
- **not staff** → `403`

## Session policy
- **Staff:** session expiry 12 h, refreshed on activity (`StaffSessionPolicyMiddleware`).
- **Learners:** 30 days, refreshed on activity.
