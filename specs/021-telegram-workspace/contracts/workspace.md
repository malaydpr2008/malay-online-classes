# Contract: the Telegram menu (permission `telegram.run_telegram`, hidden without a token)

| Address (`/cms-admin/`) | What |
|---|---|
| `telegram/chats/` | List; **Add a chat** (group, channel) |
| `telegram/chats/<id>/` | GET the page; POST `action` = `check`, `audience`, `joining`, `new_link`, `topic`, `leave`, `mute`, `unmute`, `remove`, `allow_back` |
| `telegram/requests/` | Waiting requests, oldest first; POST `approve` / `decline` |
| `snippets/telegram/post/` | List (status filter, search in the text), write, change |
| `telegram/posts/<id>/` | The post's page; POST `action` = `to_me`, `send`, `schedule`, `unschedule`, `retry`, `seen`, `pin`, `unpin`, `delete` |

- Every action is a POST with CSRF; send, delete and leave ask "Are you sure?" first (a confirm page without JavaScript
  isn't needed: the buttons sit inside a closed `<details>`).
- While a post is sending, its page reloads its results every 3 s (`<meta http-equiv="refresh">`).
- Rights and what is lost without them: `can_invite_users` joining · `can_delete_messages` deleting posts older than 2 days ·
  `can_pin_messages` pinning (groups) · `can_restrict_members` mute and remove · `can_manage_topics` making topics (groups
  with topics) · `can_post_messages`, `can_edit_messages` posting, editing and pinning (channels).
- Attention: "Join requests" → `telegram/requests/`; "Telegram posts that failed" → the post list filtered.
- Quick action: "New Telegram post".
