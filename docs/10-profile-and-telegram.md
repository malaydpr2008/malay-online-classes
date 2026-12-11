# 10 · Member Profiles & Telegram

**Owner, 2026-12-09:** "We are not creating the community site differently. Indeed we'll enhance profile in our main
website." The plan first drafted as a separate site (`community.malayonlineclasses.in`, 2026-12-08) is part of this
site now: no second website, no second sign-in, no account copies to keep in step. This doc carries its ideas over.

## 1. Purpose
People **register** with the site's existing sign-up, add their **phone** on one short screen right after, may add a
few more details, and get a **profile**
(badges later). The point is to **connect people to us and then reach them on Telegram**: from the staff workspace,
staff post announcements, events, media and information to our Telegram groups and channels, manage those groups and
message registered members.

The website is the **register and the control panel**. Telegram is where the conversation happens.

What a person does:
1. **Register** with the existing sign-up (name, email, password; or Google/Facebook), unchanged. Once signed up,
   a welcome card asks only for their phone (the name is already collected at sign-up). Everything else in the profile (§3)
   is optional, filled whenever they like.
2. **Profile:** sees and edits it at `/me` (the existing profile page: photo, name, email, phone, language), which
   gains a "More about you" section. Badges come later.
3. **Connect Telegram:** one tap opens our bot; they press Start and share their phone with one tap. Telegram is now
   linked and the phone verified, free (§5).
4. **Join our groups:** `/me/telegram` and the bot's `/groups` list the groups and channels meant for them; the bot
   lets in only registered members where a group asks for approval.

What staff do (in `/cms-admin/`, §7): post to many groups and channels at once (text, photos, files, polls),
schedule, pin, edit, delete; create events with reminders and RSVP; send announcements to linked members (all or a
filter); manage groups (invite links, join requests, remove/ban, topics); see who is linked and who joined; the
member list with filters and export.

**Not planned:** a social feed on the website (members' posts, follows): the conversation is on Telegram.
WhatsApp/SMS sending. Mobile apps for this (the website works on phones).

## 2. Accounts: what changes
The account is the one from slice 001 (`accounts.User`: email login, `full_name`, `phone` (E.164, optional today),
`preferred_language`, `avatar`; `ConsentRecord`; data export; deletion). Changes:

| Change | Notes |
|---|---|
| **Sign-up stays as it is** (owner D7) | The sign-up form (name, email, password, terms), email verification and Google/Facebook sign-in are not changed. |
| **Phone once signed up** (owner D6, D7; the name is already collected: the email form requires it, Google/Facebook fill it) | Sign-up still ends where it does today (back to the page the person came from; `finish()` in `components/auth/forms.tsx` is not touched). On that page, a **welcome banner** under the header (server HTML revealed by the shell script from `window.mocSession`, like the staff links; no JS budget; in the page flow, so it pushes the page down and never covers content: owner, 2026-12-09) says "Add your phone number" and opens `/me/welcome`: one field, phone (India +91 by default, any country, stored E.164), **Save** or **Later**. It shows while the account has no phone and the person has not chosen Later; after Later, only `/me` keeps a gentle card. Never a redirect or a block. The session answer gains one field, `ask_phone`. |
| **Nothing is forced to read or learn** (owner D6) | Articles, courses, lessons, Answers and every public page stay open to everyone, signed in or not, whatever the profile holds. No step, bar or redirect stands between a person and the content. Only connecting Telegram needs a phone (it is what the bot verifies). |
| Profile details | §3; new models, no change to `User` beyond the phone rule |
| Short bio | ≤ 160 chars, on the profile |
| `phone_verified_at` | Set when the same number is shared from Telegram (§5); a changed phone clears it |
| Data export and deletion | Include profile answers, the Telegram link, RSVPs and deliveries; deletion unlinks Telegram and (if staff chose "remove on deletion") removes the person from our groups |

## 3. Profile details
A set of easy, basic questions, **all optional** (owner D6); the list is data, so the owner can change it later
without code. **Built in slice 019** (app `profiles`, `specs/019-member-profiles/data-model.md`):
**ProfileQuestion** (`key`, `label_en/hi`, `hint_en/hi`, `kind` `text`·`choice`·`multi`·`subjects`, `max_length`,
`shown_if` (one choice of another question), `sort_order`, `archived`; no `required`: nothing is) with inline
**ProfileChoice** (stable `key`, `label_en/hi`, `archived`), and **ProfileAnswer** (`user`, `question`, `text` or
`choices` keys). Settings → Profile questions (Admin) edits them; nothing is deleted, only archived.

| Field | When asked | Notes |
|---|---|---|
| Name | At sign-up (already required today; Google/Facebook fill it) | The account's `full_name`; email is the login; nothing new to ask |
| Phone | Once signed up (welcome card → `/me/welcome`) | The account's `phone` (exists today, optional, E.164 checked) |
| City / town | Optional | Free text |
| State | Optional | From a list |
| I am a | Optional | Student · Parent · Teacher · Working professional · Other |
| Class / course / exam | Optional (shown for Students) | From a list (the site's subjects) |
| School / college / institute | Optional | Free text; "Shreeji Tutorials" as a choice |
| Subjects of interest | Optional | Multi-select (Subjects) |
| What I want to learn | Optional | Short free text |
| Preferred language | Optional (defaults to the site language) | The account's `preferred_language` |
| How did you hear about us | Optional | List + other |
| Photo | Optional | The account's `avatar` |
| Short bio | Optional | ≤ 160 chars |
| Consent to updates on Telegram | When connecting Telegram | A `ConsentRecord` (purpose `telegram_updates`, text version) |

Each question is one tap or a few words, so a person can fill them in about a minute. There is no "complete" or
"incomplete" profile: `/me` shows an "Add more about you" note above the empty questions, which the person can
dismiss. Staff filters treat an empty answer as "not given". The `phone` column stays optional in the database
(`blank=True`, as today): nothing is forced.

## 4. Pages (account pages: client components in `AuthMessages`/`AccountShell`, not the shell; no cost to the home JS budget)
```
/auth/*             unchanged (login, signup, verify, reset, callback, error)
/me                 the existing profile page (photo, name, email, phone, language; `ProfileForm`) stays and gains
                    "Member since", a "More about you" section (the optional questions and bio), a badges row later
                    and (slice 020) the Telegram card
/me/welcome         phone only, Save or Later (from the welcome card)
/me/telegram        (slice 020) "Open Telegram" button, the steps in pictures, status refreshes when linked
```
`/me/learning`, `/me/questions`, `/me/security`, `/me/privacy` stay as they are.

## 5. Telegram: one bot, Bot API only ([ADR-0018](adr/0018-telegram-bot-api-only.md))

### What a bot can and cannot do
| Can (as an admin with the right permissions) | Cannot |
|---|---|
| Post text, photos, albums, documents, polls, quizzes to groups, channels and forum topics; link buttons | **Create a group or channel** |
| Edit, pin, unpin, delete its own posts | Message a person who has **not pressed Start** |
| Make and revoke invite links (expiry, member limit, "approval needed") | Find a person by phone number |
| Approve or decline join requests | **List all members** of a group (only admins, the count, or one person by id) |
| Ban, unban, mute; set title, description, photo; create and close forum topics | Read messages from before it joined; see ordinary group messages where it is not admin |
| Message anyone who pressed Start; ask them to share their phone (one tap) | Schedule inside Telegram (our worker schedules) |
| Receive updates by webhook: joins, leaves, join requests, button taps, messages to the bot | More than about **30 messages a second** overall, about **20 a minute to one group**; uploads over **50 MB** (*check in the spike*) |

### Linking a member (and verifying the phone for free)
1. `/me/telegram` → `https://t.me/<bot>?start=<one-time code>` (`LinkCode`, 15 min, single use).
2. Start → the bot links the Telegram user to the account, in their language, and names the account (short name and
   partly hidden email) so a wrong link is noticed ("This is not my account" undoes it).
3. A **"Share my phone number"** button → if it matches the account's phone, the number is verified; an account
   without a phone gets it, verified; a different number is neither verified nor kept (D9).
4. (Slice 021) `/groups` in the bot and "Your groups" on `/me/telegram` list the chats meant for them, with the link.
5. `/stop` (or blocking the bot) stops direct messages; the profile shows "Telegram updates off". A profile switch
   does the same.

### Groups and channels (built, slice 021)
Staff create the group or channel **in the Telegram app** (≈ 30 seconds), then press "Add a group" or "Add a channel" on
Telegram → Chats: Telegram opens its own picker with the bot's rights already chosen. Telegram tells the bot
(`my_chat_member`) → the chat appears in the workspace with the rights the bot misses. The bot stays only where staff
with `telegram.run_telegram` (and their own Telegram connected) added it; anywhere else it leaves and keeps nothing.

Staff set who a chat is for (profile answers, "phone verified", or every connected member) and how people join. **One
link per chat** (021 research R3; personal links per member were dropped: the bot checks who asks, so a forwarded link
lets nobody in):
- **The bot approves** (recommended for groups): a connected member the chat is for gets in within seconds; somebody who
  isn't registered is told where to register and declined, and nothing about them is stored; a registered member the
  chat isn't for waits for staff (Telegram → Join requests).
- **Anyone with the link**, for public channels. A new link always ends the old one.

Telegram never lists a group's members to a bot, so a chat's page shows connected members only; staff can mute them for a
while, remove them and allow them back. What people write in our groups reaches the bot and is dropped before the
database: no row, no log line, no answer.

### Sending reliably (built, slice 021)
The default Celery `worker` (no new queue or service) walks a post's `Delivery` rows. Each row is claimed with one UPDATE
before its chat is called, so two presses or two workers can't send twice. Limits are counted in Redis: 25 messages a
second in all, 18 a minute to one group (an album counts each photo). `retry_after` is honoured; a failed connection is
tried again after 5, 20 and 60 s. **When Telegram never answered, the row is "Not sure" and is never repeated by
itself**: staff look in the chat and decide. Other refusals are shown in plain words (`telegram/reasons.py`), and only
the failed chats can be tried again.

Photos and documents come from the Wagtail library (documents ≤ 25 MB) and are uploaded once; the other chats reuse
Telegram's `file_id`. Video: post a YouTube or lesson link, or send from the Telegram app. Telegram lets a bot correct
the text and the buttons of a sent post, not its photos, poll or chats.

### Events and messages to members (built, slice 022)
An **event** holds the facts; its announcement, reminders (a day and an hour before), changes and cancellation are
posts whose words are built from the event. Going / Maybe / Can't are buttons under it. Everybody's tap counts once
(D11): a registered member is shown by name, of anybody else only a code is kept (HMAC of the Telegram id), for 30
days. The numbers on the buttons follow within seconds, at most every 10 s per group. The last reminder also goes to
members who said Going or Maybe (D12).

A **message to members** is a post to people instead of chats: everybody connected, or those with certain answers, a
verified phone, or in certain chats. One row per member, claimed before sending, so nobody gets it twice and whoever
sends `/stop` halfway gets nothing more. 20 a second, in batches of 10 s, so posts and emails never wait behind it.

### Automatic posts (built, slice 023)
Once a minute the bot looks for courses, articles, Answers and lessons that visitors see for the first time, and writes
the post: the page's share card, its title and short text, and a button to the page. It is a **draft** that staff send
(D14); per kind it can be "Send it by itself" (10 minutes later, the day's lessons at 7 pm) or "Nothing". A new lesson
joins that day's one post for its course (D15). Each chat has a language (D16); a page written in one language only goes
out in that one. Until staff change its text, the draft follows the page. A page makes one post ever.

### Webhook
`POST /api/v1/telegram/webhook/` through the existing tunnel, registered with a `secret_token`; a request
without the matching `X-Telegram-Bot-Api-Secret-Token` is refused. `TELEGRAM_BOT_TOKEN`
is the only secret, in the server's environment and never logged; the webhook secret is derived from it and Django's
secret key, and a deploy registers both. The ops alert bot (Uptime Kuma, `docs/09-ops.md`)
stays a separate bot. Tests and CI use a **fake Bot API** (records calls, sends updates).

## 6. Data (new app `telegram`; profile models in `accounts`)
Ids, timestamps and admin registration follow the existing apps (`new-api-resource` skill). Text is Unicode (Hindi and
English).
- **TelegramAccount** — `user` (1:1), `tg_user_id` (unique), `username`, `first_name`, `linked_at`, `updates_off_at`,
  `blocked_at`, `phone_mismatch_at` (built, slice 020). The verified number is on the account: `User.verified_phone`
  and `phone_verified_at`; a phone counts as verified only while it equals `verified_phone`.
- **LinkCode** — one-time code for the start link, stored as a hash (built, slice 020).
- **TelegramSettings** — one row: open to all members or staff only (D10; built, slice 020).
- **Chat** — `tg_chat_id`, `kind`, `title`, `username`, `is_forum`, `rights`, `member_count`, `audience`
  (`{answers, verified}`), `join_mode` (`off`·`approval`·`open`), `invite_link`, `added_by`, `removed_at` (built, 021).
  **Topic** — a forum topic the bot has seen. **Membership** — a connected member in a chat: `state` (`in`·`left`·
  `removed`), `muted_until`. **JoinRequest** — a connected member who asked: `state` (`waiting`·`approved`·`declined`·
  `gone`), `decided_by`; kept 90 days after the decision. Strangers never get a row.
- **Post** — `author`, `kind` (`text`·`photos`·`document`·`poll`·`quiz`), `body` (Wagtail rich text, turned into
  Telegram's HTML by `telegram/markup.py`), photos, document, poll fields, buttons, `silent`, `pin`, `targets`, `send_at`,
  `status`, `sent_files`. **Delivery** — the post in one chat (and topic): `status`, `message_ids`, `error`, `note`
  (built, 021).
- **Event** — `title`, `body`, `image`, `starts_at`, `ends_at`, `place`, `link`, `language`, `targets`, `remind_1d`,
  `remind_1h`, `tell_people`, `status`, the three totals; its announcement, reminders and notices are Posts with
  `event` and `part`. **EventAnswer** — `event`, `person` (a code), `user` (if connected), `answer` (built, 022).
- A message to members is a **Post** with `to=members`, `audience` (`{answers, verified, chats}`) and `body_hi`.
  **MemberDelivery** — the post for one member: `status`, `message_ids`, `error`; kept 90 days (built, 022).
- **SavedText** — `name`, `body`, `body_hi`: the start of a post or message (built, 022).
- An automatic post is a **Post** with `source`, `source_key` (the page's `translation_key`) and `follows`; its button
  has `label_hi` and `url_hi`, its chats a `language`. **AutoRule** — one per kind: `mode` (`off`·`draft`·`send`),
  `targets` (empty = every chat), `since`. **Noticed** — `kind`, `key`, `post`: a page that was new once (built, 023).
- **HandledUpdate** — the id, kind and outcome of each update, kept 7 days so none is handled twice; never its
  content (built, slice 020).
- Later: **InboxMessage** (members' messages to the bot); **Badge**, **MemberBadge** (`given_by`, `visible`);
  **Score** for the owner's ranking tool.

## 7. Staff workspace (`/cms-admin/`, staff 2FA policy as everywhere)
A new menu group **Telegram** (placed in `workspace/menu.py` `GROUPS`/`ORDER`, which `test_every_item_is_grouped`
checks), and the existing Learners report grows (no second people list):

| Screen | What |
|---|---|
| Reports → **Learners** (existing) | Gains profile columns and filters on every profile field, Telegram linked, phone verified, joined which chats; its member page shows the profile; CSV export. Same permission (`workspace.view_learners`) and the same audit kinds (`learner_viewed`, `report_exported`) |
| Telegram → **Chats** (built, 021) | Groups and channels, missing rights, member count, audience, join mode and link, topics, registered members (mute, remove, allow back), leave |
| Telegram → **Join requests** (built, 021) | Registered members a chat isn't set up for: let in or decline |
| Telegram → **Posts** (built, 021) | Draft, scheduled, sent; one form → many chats (and forum topics): formatted text, up to 10 photos, a document, a poll or quiz, link buttons, silent, pin. Saving never sends: the post's page shows it as Telegram will, sends it to the author only, sends it now or at a time, lists the result per chat, tries failed ones again, corrects, pins and deletes everywhere |
| Telegram → **Events** (built, 022) | Announcement, reminders (IST), Going / Maybe / Can't buttons and their counts (names for connected members); change, tell the chats, cancel, delete |
| Telegram → **Messages to members** (built, 022) | Who gets it → how many people → send or schedule → progress, stop, failures; warns from the 3rd message in 7 days (O8) |
| Telegram → **Saved texts** (built, 022) | Texts in en/hi to start a post or message with |
| Telegram → **Automatic posts** (built, 023) | Per kind: nothing, a draft, or by itself, and for which chats; the language of each chat. The drafts wait under Posts and on the dashboard |
| Dashboard | A KPI row (phone given, Telegram linked, phone verified) beside the existing ones (`workspace.metrics`); "Needs your attention": pending join requests and failed sends through `workspace.attention.register`; "New post" and "New event" through `workspace.quick_actions.register` |

**Automatic posts:** publishing a new course, article or Answer can make a Post (draft for staff to approve, or sent
at once: the owner's choice per kind) to the chats chosen for that kind. In-process (signals → Celery), no internal API.

Staff screens are in English, like the rest of the workspace.

## 8. Privacy (DPDP Act 2023)
| Data | Why (shown at sign-up and in the Privacy Policy, en/hi) |
|---|---|
| Name, email, phone | Your account; contacting you; checking it's really you on Telegram |
| Profile details | Sending you the right groups, events and information |
| Telegram id and username | Sending you updates and invite links on Telegram |
| Event answers, groups joined | Planning events; knowing who is in which group |

Not collected: location tracking, contacts lists, analytics or ad ids.

- **Consent:** sign-up accepts Terms and Privacy (existing `ConsentRecord`); connecting Telegram has its own tick
  "Send me updates on Telegram" (recorded with time and text version), withdrawn any time by `/stop` or the switch.
- **Who sees what:** name, photo, bio and (later) badges are seen by the member and staff (public profiles: O4).
  Email, phone and details: the member and staff only, never other members. CSV export: Admins, logged. Every staff
  view of a member's page and every export is an `AuthEvent` (as `learner_viewed`, `report_exported` today).
- **Rights:** see and edit (profile), download (the existing export), delete (the existing deletion), stop Telegram
  messages any time. A grievance contact is named on the site (O7).
- **Telegram rules we keep:** message only people who pressed Start and did not `/stop`; never import phone lists into
  Telegram; keep broadcasts useful and not too frequent (O8); Telegram's Terms and Bot Developer Terms apply.
- A lawyer checks the texts before launch (O3).

## 9. Success measures
- New person: signed up and phone added in **about 1 minute**; Telegram linked in **under 30 seconds** more.
- No public page asks for sign-in, a phone or profile details before showing its content (E2E as a visitor and as a
  new account with an empty profile).
- A post to 10 chats goes out in **under 1 minute** from one form; delete removes it from all.
- An announcement to 5,000 linked members finishes in **under 5 minutes** with every failure listed (fake Bot API).
- No phone number or email reachable by anyone but the member and staff (tests).
- Public pages unchanged: the home JS budget, LCP and CLS stay as they are.

## 10. Decisions
| # | Decision | Date |
|---|---|---|
| D1 | One account for everything; no separate community site and no second sign-in. The `community-malay-online-classes` repo is removed | 2026-12-08, 2026-12-09 |
| D2 | **Purpose:** register people (name, email, **phone required**, other details), give them a profile (badges later), then reach and manage them on **Telegram** from the website | 2026-12-08 |
| D3 | No minimum age, no guardian consent for these profiles (institute student records keep `docs/07-institute.md`'s own rule) | 2026-12-08 |
| D4 | Website only; no mobile apps for this now | 2026-12-08 |
| D5 | Ranking is a future admin tool; badges "no hurry" | 2026-12-08 |
| D6 | Nothing is forced to see articles, courses or anything else. The name is already asked at sign-up; only the phone is asked once signed up; every other profile question is basic, easy and optional (decides O2 and O6) | 2026-12-09 |
| D7 | The existing sign-up is not disturbed: the phone is asked on its own screen right after it, not in the sign-up form | 2026-12-09 |
| D8 | The bot is **@MalayOnlineClassesBot** (decides O1); its token goes only onto the server | 2026-12-10 |
| D9 | A number shared in Telegram is saved to a profile that has none, and verified; a number different from the website's is not verified and the website's stays | 2026-12-10 |
| D10 | Telegram opens to staff first; an Admin opens it to all members in Settings after the lawyer's check (O3) | 2026-12-10 |
| D11 | Everybody's tap on an event counts; names only of registered members, the others as a code that can't be read back | 2026-12-11 |
| D12 | Members who said Going or Maybe also get the last reminder themselves (off per event, and for whoever turned messages off) | 2026-12-11 |
| D13 | Messages to members: a warning, never a block, once 3 went out in 7 days (the recommendation, decides O8) | 2026-12-11 |
| D14 | Automatic posts for new courses, articles and Answers start as a draft that staff send; can be changed per kind | 2026-12-11 |
| D15 | New lessons of a published course: one post a day per course | 2026-12-11 |
| D16 | Automatic posts use the language set for each chat | 2026-12-11 |
| D17 | The lawyer's check is done (by phone): as an educational website nothing else is asked about age or parents, and the texts may be used (decides O3). Version 1.0 of the Terms and the Privacy notice says what Telegram, groups and events keep | 2026-12-11 |
| D18 | Questions and complaints: Malay Dixit, `support@malayonlineclasses.in`, on `/contact` and in the Privacy notice (decides O7) | 2026-12-11 |

| # | Open question | Recommendation | Needed by |
|---|---|---|---|
| O4 | Public profile pages (anyone sees name, photo, badges) | Not now | Later |
| O5 | Creating Telegram groups from the website (needs a user-account login on the server) | No (ADR-0018); if ever, a separate organisation account, never a personal one | Later |
| O9 | Who may use the Telegram screens | Built (021) for Super Admin and Admin, one permission `telegram.run_telegram`; a "Community manager" role later if needed | Later |

## 11. Fits the current site (checked against the code, 2026-12-09)
| Current method | How this plan keeps it |
|---|---|
| Sign-up, verify, login, social sign-in (`/auth/*`, allauth headless, `@/lib/auth`) | Not changed; no new sign-up field or redirect (D7) |
| `User` (`full_name`, `phone` optional E.164, `avatar`, `preferred_language`) | Reused as they are; new fields only `phone_verified_at` and `bio` |
| `/me` profile page (`ProfileForm`: photo, name, email, phone, language) and its sub-pages | Kept; it gains a "More about you" section; the only new page is `/me/welcome` |
| Public pages are ISR, personal bits via the shell script and `window.mocSession` (ADR-0010) | Welcome card is server HTML revealed by the shell script, one more session field; no new client provider, home JS budget unchanged |
| `ConsentRecord` (append-only, `Purpose.ACCOUNT`) | New purpose `telegram_updates`, nothing else changes |
| Data export (`accounts/privacy.py`) and deletion with a grace period (`deletion_scheduled_for`) | Export adds profile and Telegram data; Telegram messages stop when deletion is scheduled, the link is removed at deletion |
| Reports → Learners, `workspace.view_learners`, audit kinds | Extended, not duplicated |
| Workspace menu, attention and quick-action registries | New items registered the same way |
| Celery: `worker` (default) and `worker-video` (`-Q video`) | Telegram sends run on the default `worker`; no new service |
| Caddy refuses `/api/v1/internal/*` | Webhook at `/api/v1/telegram/webhook/`, outside it, through the existing tunnel |
| Public-read guard (`core/public_reads.py`) | New `me/` and webhook endpoints go in `NOT_CONTENT` |
| Secrets in the server's env; home-cloud Contract lists variables | `TELEGRAM_BOT_TOKEN` (one secret; the webhook's is derived), requested in home-cloud's coordination doc |
| Staff 2FA policy on `/cms-admin/` | Applies to every Telegram screen unchanged |
