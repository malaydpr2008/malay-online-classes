# Contract: the Telegram menu (permission `telegram.run_telegram`, hidden without a token)

Order: **Posts · Messages to members · Events · Saved texts · Chats · Join requests**.

| Address (`/cms-admin/`) | What |
|---|---|
| `snippets/telegram/event/` | List: name, next step, when, state, Going · Maybe · Can't. Filter: coming, drafts, over, cancelled |
| `telegram/events/<id>/` | The event's page; POST `action` = `to_me`, `announce`, `schedule`, `unschedule`, `notice`, `cancel`, `retry`, `delete` |
| `telegram/messages/` | List of messages to members: text, next step, state, how many got it |
| `snippets/telegram/post/add/?to=members` | Write a message: who gets it, text, Hindi text, photos or document, buttons |
| `telegram/posts/<id>/` (exists) | The page of both; for members: the number of people, the weekly warning, progress, POST `stop` |
| `snippets/telegram/savedtext/` | List, with **Write a post with it** and **Message members with it** |

- **Next step** names: draft → "Send or schedule" (event: "Announce or schedule"); scheduled → "Change or stop"; sending →
  "See progress"; announced → "See answers"; failed → "Try again"; else "Open".
- Every page starts with the buttons to its list and to "Write another".
- The event's page: the preview, "Announce it now to 3 chats" (fold-out button), or a time; afterwards the answers (names
  of registered members, number of others), the reminders with their times and results, **Change**, **Cancel the event**.
- Sending to members: "Send it now to 120 people" (fold-out button). Nobody matches → no button, and the reason.
- The weekly warning: "3 messages went to members in the last 7 days. More than that and people start turning messages
  off."
- Quick actions: "New event". Attention: "Telegram posts that failed" counts events' and messages' failures too.
