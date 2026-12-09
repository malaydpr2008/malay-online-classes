# ADR-0018 · Telegram through one Bot API bot; no user-account login on the server
- **Status:** Accepted · 2026-12-10 (the owner created the bot and approved building slice 020 on it; proposed 2026-12-09). Carried over from the Community plan
  (2026-12-08), which is now part of this site (`docs/10-profile-and-telegram.md` D1).

## Context
The owner wants to reach registered people on Telegram and manage our groups, posts, events and announcements from
the website. Telegram offers the **Bot API** (bots) and **MTProto** (full user accounts, e.g. Telethon).

## Decision
One bot, owned by this site's API (app `telegram`), using only the Bot API. Groups and channels are created in the
Telegram app and the bot is added as an admin; everything after that is managed from the staff workspace. Updates
arrive by webhook (`/api/v1/telegram/webhook/`, secret header); sending runs on the existing default Celery worker within
Telegram's rate limits.

## Rejected (for now)
- **A user-account (MTProto) session on the server:** it could create groups and add people by phone, but whoever
  steals the session controls that Telegram account; Telegram restricts accounts that automate; adding people
  without them asking is spam. If ever needed: a separate organisation account, after the owner's yes (O5).
- **A separate community website** with its own sign-in (JWT from this site): two sites, account copies kept in step
  by events, a second deployment. Rejected by the owner on 2026-12-09.

## Consequences
People must press Start on the bot before we can message them (that is also their consent); we cannot list a group's
old members, only those we see join; group creation is a 30-second manual step. The bot token is a server secret.
