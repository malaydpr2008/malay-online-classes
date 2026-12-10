# Contract: the bot in groups (adds to 020's contracts/bot.md)

`allowed_updates`: `message`, `my_chat_member`, `chat_join_request`, `chat_member`.

| Update | From | Effect | Answer |
|---|---|---|---|
| `my_chat_member`, group or channel, unknown chat | connected staff with `run_telegram` | Chat listed, refreshed | none |
| | anyone else | `leaveChat`, nothing kept | none |
| `my_chat_member`, known chat | anyone | Rights, or `removed_at` (left, kicked) | none |
| `chat_join_request` | connected, active, in the audience | `approveChatJoinRequest` | `join_approved` |
| | connected, outside the audience | Waits for staff | `join_waiting` |
| | not connected | `declineChatJoinRequest`, nothing kept | `join_register` to `user_chat_id` |
| | chat unknown, removed, or not in approval mode | Ignored | none |
| `chat_member` | connected | Membership follows | none |
| | not connected | Ignored | none |
| `forum_topic_created`, `_edited`, `_closed`, `_reopened` | group | Topic follows | none |
| `new_chat_title`, `migrate_to_chat_id` | group | Chat follows | none |
| Any other group message | | Dropped before the database | none |
| `/groups` (private) | connected | | `groups` or `groups_none` |

When staff decide: approved → `join_approved`; declined → no message.

| Key | English | हिन्दी |
|---|---|---|
| `join_approved` | You're in: {chat}. | आप {chat} में जुड़ गए हैं। |
| `join_waiting` | Thank you! Our team will look at your request to join {chat}. Filling in your profile helps: {url} | धन्यवाद! हमारी टीम {chat} में जुड़ने का आपका अनुरोध देखेगी। अपनी प्रोफ़ाइल भरने से मदद मिलती है: {url} |
| `join_register` | This group is for registered members. Register at {url}, connect Telegram from your account, then tap the link again. | यह समूह पंजीकृत सदस्यों के लिए है। {url} पर पंजीकरण करें, अपने खाते से Telegram जोड़ें, फिर लिंक दोबारा दबाएँ। |
| `groups` | Your groups: {list} | आपके समूह: {list} |
| `groups_none` | There are no groups for you yet. | अभी आपके लिए कोई समूह नहीं है। |

`join_approved` and `join_waiting` are direct answers to the person's own request; a decision staff make later goes
through `to_member` (updates on, not blocked).
