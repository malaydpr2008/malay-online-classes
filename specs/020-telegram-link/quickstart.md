# Quickstart: Telegram link (Slice 020)

## With the fake Telegram (dev, CI)
1. `just seed-profiles`, sign in, open `/me/telegram`, tick, **Open Telegram**: copy the code from the link.
2. Play Telegram: `manage.py telegram_fake start <code>`, then `telegram_fake contact +9198…`; the page changes by itself.
3. `manage.py telegram_fake sent` lists what the bot answered.

## On the real site (the owner's acceptance)
1. On the **server PC**, add `TELEGRAM_BOT_TOKEN` to the production secrets file (the way the Google and Facebook secrets
   were added). Never on the first PC, in chat or in git. The next deploy registers the bot.
2. `/cms-admin/` → Settings → **Telegram**: "Receiving messages: yes".
3. On your phone: My account → Telegram → tick → Open Telegram → Start → Share my phone number. Time it: under 30 s.
4. **Send me a test message** arrives. `/stop`, send again: nothing arrives. `/start`, send again: it arrives.
5. Change the phone on `/me`, share again: "different number", not verified. Change it back.
6. After the lawyer's check: tick **Open to all members**.
