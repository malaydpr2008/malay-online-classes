# Contract: Permissions (Slice 004)

Source: `docs/04-roles-permissions.md` "Media library" row, 002/003 CMS rules. All admin access requires the
staff 2FA policy (`cms.admin_policy`).

| Action | SuperAdmin | Admin | Content Editor | Reviewer | Instructor | Others |
|---|---|---|---|---|---|---|
| View video library, status | ✅ | ✅ | ✅ | ✅ | — | — |
| Upload video (ticket), add YouTube video | ✅ | ✅ | ✅ | — | — (deferred, "CRU own") | — |
| Edit asset (title, poster, provider switch), retry | ✅ | ✅ | ✅ | — | — | — |
| Delete unused asset | ✅ | ✅ | — | — | — | — |
| Pick a video in a lesson / block / trailer | as page edit permission (003) | | | | | |
| Publish a video lesson / masterclass | as page publish permission (003) + asset playable | | | | | |

Implementation: Django permissions `videos.add/change/delete/view_videoasset` granted to groups by a data
migration (`videos/migrations/0002_permissions`), mirrored in `accounts/roles.py` docs. Every create, change,
provider switch, retry and delete is logged in Wagtail's history (snippet log actions; retry/switch as custom
log actions `videos.retry`, `videos.provider_switch`).

Public rules: originals never served (no route, private volume); streams under unguessable tokens (clarified,
research R5); API exposes playables only for published content; `/api/v1/internal/*` is 404 at the edge; the
tusd hook requires the shared secret and a valid ticket.

Tests (`videos/tests/test_permissions.py`, `test_hooks.py`): each role × each action (admin views and API);
ticket forged/expired/oversized/wrong type → rejected; Instructor and Learner → 403; delete in-use asset → refused
with usage list.
