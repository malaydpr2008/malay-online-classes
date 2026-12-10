# Quickstart: Telegram link (Slice 020)

## With the fake Telegram (dev, CI)
1. `just seed-profiles`, sign in, open `/me/telegram`, tick, **Open Telegram**: copy the code from the link.
2. Play Telegram: `manage.py telegram_fake start <code>`, then `telegram_fake contact +9198…`; the page changes by itself.
3. `manage.py telegram_fake sent` lists what the bot answered.

## On the real site (the owner's acceptance)
1. At the **server PC's** keyboard, once this slice is live (home-cloud R32): in the `home-cloud` folder `git pull` and
   `sudo infra/apps/apply.sh`; `sudoedit /etc/home-cloud/apps/secrets.env` and put the token after
   `TELEGRAM_BOT_TOKEN=`; then `sudo hc-apps env && sudo hc-apps up && sudo hc-apps setup`. Never on the first PC, in
   chat or in git.
2. `/cms-admin/` → Settings → **Telegram**: "Receiving messages: yes".
3. On your phone: My account → Telegram → tick → Open Telegram → Start → Share my phone number. Time it: under 30 s.
4. **Send me a test message** arrives. `/stop`, send again: nothing arrives. `/start`, send again: it arrives.
5. Change the phone on `/me`, share again: "different number", not verified. Change it back.
6. After the lawyer's check: press **Open to all members**.
