# Quickstart: Telegram workspace II (Slice 022)

## With the fake Telegram (dev, CI)
`manage.py seed_telegram` also makes an event, a saved text and a message. `telegram_fake tap --event 1 --answer going --by
5002` plays a tap. `telegram_fake sent --chat N` lists what was sent.

## The owner, on the live site (Telegram still staff-only), from the menu only
1. ☰ → Telegram → **Events** → Add event: "Test event", one hour and five minutes from now, your three chats. Save.
2. **Send to me only**, look. Then **Announce it now**.
3. In Telegram tap **Going**, then **Maybe**. The numbers follow; the event's page shows your name.
4. Five minutes later the one-hour reminder arrives in the chats and to you.
5. **Change** the place: the announcement changes. **Cancel the event**: it says so, and the buttons are gone.
6. ☰ → Telegram → **Messages to members** → Write a message, to everybody. The page says how many people. Send it.
7. ☰ → Telegram → **Saved texts** → add one, press **Write a post with it**.
