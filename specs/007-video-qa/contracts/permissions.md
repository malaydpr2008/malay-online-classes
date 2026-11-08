# Permissions: Video Q&A (Slice 007)

Follows `docs/04-roles-permissions.md` (row "Q&A questions"). All admin access is under the staff 2FA policy.

| Action | Super Admin | Admin | Content Editor | Reviewer | Instructor | Learner | Visitor |
|---|---|---|---|---|---|---|---|
| View published Questions | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Create / edit Questions | ✅ | ✅ | ✅ | edit | — | — | — |
| Publish / unpublish | ✅ | ✅ | through review when the workflow is on | ✅ | — | — | — |
| Delete Questions | ✅ | ✅ | — | — | — | — | — |
| Suggestion queue: view, accept, decline, reopen, create Question | ✅ | ✅ | ✅ | ✅ | — | — | — |
| Submit, view own, withdraw own, change own credit | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | sign-in prompt |
| Moderate comments on Questions | ✅ | ✅ | — | ✅ | — (no course) | — | — |

Implementation:
- Page permissions on `AnswersIndexPage` granted by migration to the existing groups, mirroring `CoursesIndexPage` (002/003 site setup).
- `qa.review_suggestion` granted by migration to Super Admin, Admin, Content Editor and Reviewer groups.
- Learner endpoints check ownership in the queryset (`user=request.user`), so other ids are 404.
- Queue decisions and Question publishes are audit-logged without suggestion text (R16).
