# Quickstart: Telegram workspace I (Slice 021)

## With the fake Telegram (dev, CI)
`manage.py seed_telegram` makes three chats and a draft. `telegram_fake added --chat -1001 --by <your chat>` plays "the bot
became an admin"; `telegram_fake join --chat -1001 --by 5002` plays a join request; `telegram_fake sent --chat -1001` lists what
was sent there.

## With real groups (the owner, after the deploy; Telegram still staff-only)
1. My account → Telegram: your own Telegram is connected.
2. In the Telegram app make two test groups and a channel.
3. `/cms-admin/` → Telegram → Chats → **Add a group** / **Add a channel**: pick each one. They appear in the list.
4. On the website (not in the Telegram app, whose own "Posts" asks for Premium): Telegram → Posts → add one: type "Photos",
   text with a bold word, one photo, a button. Tick the three chats. **Save and go to sending**; the next page has **Send to
   me only** and **Send it now**. Telegram → Posts lists it, and opens that page again.
5. Correct a word: it changes in all three. **Delete it everywhere**: it is gone from all three.
6. Schedule one for 2 minutes later.
7. Set a group to "The bot approves". Open the link from a phone that isn't registered: declined, with where to register.
