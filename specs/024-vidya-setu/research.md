# Research: Vidya Setu opens (Slice 024)

**R1 · Keeping institutes apart.** Three walls, no row level security.
1. One entry: every address with an institute in it goes through `InstituteView`, which finds the *person* (account +
   slug) and not the institute. No person, no institute: 404.
2. One way to query: rows of an institute are read with `Model.objects.of(institute)`. A test reads the source of the app
   and refuses any other use of `.objects` on these models, outside the few named functions that need it.
3. From slice 025, where rows point at rows: composite foreign keys `(institute, id)`, so PostgreSQL refuses a
   cross-institute reference.

*Row level security* was considered. It needs the institute set in every transaction (requests run without one today),
in every task and migration, and PostgreSQL skips it for a superuser, which is what the CI database user is: the tests
would pass without testing it. The automatic other-institute test covers the same mistakes and is seen to fail. Looked at
again in 031, before outside institutes join.

**R2 · Roles are an array on Person** (`roles`, checked against four names, never empty), one row per person and institute.
Django groups are ours and carry `is_staff`; using them would open `/cms-admin/`.

**R3 · The second step lives in the session.** A typed code writes `{user, until}` into the Django session (server-side,
`cached_db`), so "this device" is the browser's session and signing out ends it. Codes: 6 digits, HMAC in the database, 10
minutes, 5 tries, one live code per person, 5 codes an hour. Not an allauth authenticator: that would change the existing
sign-in (D7) and ask for it on the whole website. `policy.session_used_mfa` counts instead (US3.5).

**R4 · Sending the code.** `messages.to_member` respects /stop, `messages.reply` is for the bot's own talk. A third door
`messages.code` sends to a connected person whatever the updates switch says, because they pressed a button for it. Its
text never reaches a log. The door returns False when there is no connection or the bot is blocked. An SMS provider can
later stand beside it in `setu.step`.

**R5 · Who may connect Telegram.** `telegram.access.available_to` is "staff, or open to all". An app may now add a reason
(`access.also_for(rule)`); `setu` adds: people of an institute, and whoever may apply. Telegram stays unaware of `setu`.

**R6 · The paper is stored in PostgreSQL** (`bytea`), not on disk. Files under `/media/` are public by address, and a new
private folder needs a change on the server and in its backup (home-cloud). One paper per application, at most 5 MB, a few
dozen, deleted after 90 days: small enough, in the backup by itself, and gone with its row. Photos of students (025) need
the folder; asked for in that slice.
Photos are re-encoded (longest side 2000, JPEG), which removes EXIF and GPS. PDFs are checked for their first bytes and only
offered as a download (`attachment`, `nosniff`), never shown inside our site.

**R7 · Invitations are links, not emails.** The head knows the phone number, not which email the person registered with; and
300 emails a day are for more important things. The token is in the link, its SHA-256 in the database. Who accepted is told to
the heads, so a link that went to the wrong person is seen and undone.

**R8 · The last head.** Every change that could remove a head locks the institute's row first (`select_for_update`), then
counts. Deleting a website account isn't blocked (D7, and it is a right): an institute without a head is shown to the owner.

**R9 · The owner's permission.** `setu.run_setu` is given to no role, so only Super Admins (who pass every check) have it: V3
says the owner approves.

**R10 · Web.** `/setu/…` pages are client pages like `/me/…`, in their own component folder with a guard test, so the home
page's script doesn't grow (SC-005). Wordings live in one namespace `setu`, sent only to these pages.
