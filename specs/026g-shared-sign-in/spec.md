# Feature Specification: One shared sign-in for all Malay Online Classes sites (Slice 026g)

**Feature Branch**: `026g-shared-sign-in`

**Created**: 2026-12-18

**Status**: Accepted by the owner 2026-12-18 (questions answered in *Clarifications*); plan, tasks and analyze done 2026-12-18; implementation waits for the owner's go.

**Input**: owner, 2026-12-18: "can we have common user signin. i am planning to have one common member signin for all
my malayonlineclassess", and on the community page: "is it not possible to click signup at community page which open
google login and we are done with common membership?"

**Overall plan**: `home-cloud/docs/10-community-and-shared-sign-in.md` (four specs in three repos). This is spec 1 of 4.
The first site to use it is the community site (`moc-community` spec `007-sign-in-through-main-site`); Story Studio
follows in its own spec.

**Who uses it**: members of any Malay Online Classes site, mostly on phones, in Hindi or English; the owner, who
blocks or deletes an account once for every site.

**Not in this slice**: changes to the community site or Studio (their own specs); sharing any table or cookie across
sites; signing in apps outside the owner's own sites; a separate sign-in program.

## Facts this spec relies on (read from the repo, 2026-12-18)

| Fact | Where |
|---|---|
| django-allauth 65.21.1 is installed, and it ships an OpenID Connect provider (`allauth.idp.oidc`: authorize, token, userinfo, logout, JWKS and discovery endpoints; per-site *clients* with allowed return addresses and an optional *skip consent*) | `apps/api/uv.lock`, the installed package |
| The site runs allauth **headless only** (`HEADLESS_ONLY = True`); sign-in pages are the web app's (`LOGIN_URL = "/auth/login"`) on the same address as the API, so the browser's session works for both | `apps/api/config/settings/base.py` |
| Sign-in today: **email + password** (a 6-digit code verifies a new address and resets a password), Google, optional 2FA (TOTP, recovery codes); staff must use 2FA | same file; `docs/04-roles-permissions.md` |
| Learners stay signed in 30 days; staff sessions end after 12 h idle | same file |
| Accounts can be deleted with a 30-day grace period | `ACCOUNT_DELETION_GRACE_DAYS` |

## Clarifications

### Session 2026-12-18 (owner)

- Q1: Sign in by an emailed code with no password? → A: "We want to keep login and signup easy and secure." **Yes:**
  from another site, members choose Google or email with a 6-digit code (no password needed; allauth's sign-in by
  code). A member who has a password may still use it. Codes keep the site's limits (15 minutes, 5 tries); staff
  still pass 2FA.
- Q2: Every member who signs in on another site gets a Malay Online Classes account (a Learner here)? → A: **Yes**
  ("thats a good thing to make as many members for malayonline classess indirectly"). No newsletters or course
  emails to them unless they choose so.
- Q3: Wording → A: **as recommended**: "Malay Online Classes account"; terms line "One account works on all Malay
  Online Classes sites. Each site receives only your name, email and photo." plus its Hindi version.

### Session 2026-12-18 (owner, `/speckit-clarify`)

- Q4: The email code with no password is one switch for the whole site: main site too, or only for members coming
  from other sites? → A: **Everywhere.** The main site's own Sign in and Sign up pages also offer "email me a code";
  sign-up needs only name, email and the terms tick, a password is optional; existing passwords keep working; same
  limits (15 minutes, 5 tries). This is the one planned change to the main site's own sign-in (FR-015).
- Decided without a question (no owner choice; recorded so the plan follows it): the email screen for another site is
  the main site's existing sign-in page, opened with a line naming the requesting site and without the site's menus
  (FR-005); a new account made through another site records its consent with the requesting site's name.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - One click on another site's Google button signs the member in (Priority: P1)

A member on another site (first: `community.malayonlineclasses.in`) taps **Continue with Google**. Google's account
chooser opens, they pick their account, and they are back on the page they started from, signed in. No main-site screen to read or fill in is
shown on the way (at most a moment of "Opening Google…"). If they are already signed in on the main site, they come straight back signed in,
with no Google screen at all.

**Why this priority**: this is what the owner asked for: one-click Google on the other site, one shared account.

**Independent Test**: with a test site registered as an allowed site, start its "Continue with Google" with a new
Google account: the main site gets one new account, the test site gets the same account number on every later
sign-in, and the browser shows no main-site screen to read or fill in.

**Acceptance Scenarios**:

1. **Given** a visitor signed in nowhere, **When** they choose Google on an allowed site, **Then** they pass Google's
   chooser once and land back on that site's starting page, signed in, and a main-site account exists for them.
2. **Given** a member already signed in on the main site, **When** they choose Google (or plain "Sign in") on an
   allowed site, **Then** they are back on that site signed in within a few seconds, with no screen to fill in.
3. **Given** a member whose email already has a main-site account (password or Google), **When** they use Google
   with the same verified email on an allowed site, **Then** they get that same account, not a second one (as the
   main site's own Google sign-in does today).
4. **Given** a staff member with 2FA, **When** they sign in through another site, **Then** the main site asks for
   their 2FA code first, as it does today.

---

### User Story 2 - Sign in by email from another site (Priority: P1)

A member without Google chooses **Continue with email** on another site. They see a plain, bilingual screen on the
main site's address (the site's name and the requesting site's name, nothing else), enter their email and the
6-digit code (or their password, if they have one; Q1), and land back on the page they started from.

**Why this priority**: many members have no Google account, or prefer email.

**Independent Test**: from a test allowed site, sign in with an email that has no account: one code arrives, the
account is made and verified, and the member is back on the test site signed in.

**Acceptance Scenarios**:

1. **Given** an email with no account, **When** the member enters it and the code, **Then** a verified account is
   made and they return to the requesting site.
2. **Given** a wrong or expired code, **When** they submit it, **Then** they see the same bilingual message and limits
   as the main site's own sign-in (5 tries, 15 minutes).
3. **Given** the member presses Back or closes the screen, **When** they return to the requesting site, **Then** they
   are simply not signed in; nothing is half-made.

---

### User Story 3 - The owner controls which sites may use the sign-in (Priority: P1)

Only sites the owner registered may ask the main site to sign members in, and only to the return addresses
registered for them. Each site receives the member's account number, email (only if verified), name and photo,
nothing more.

**Why this priority**: without it, any website could pass members' identities around under the owner's name.

**Independent Test**: a request from an unregistered site, or to an unregistered return address, is refused with an
error page and no redirect; a registered site's answer contains only the listed facts.

**Acceptance Scenarios**:

1. **Given** an allowed site, **When** it asks with a return address that is not registered for it, **Then** the
   request is refused and the browser is not sent there.
2. **Given** the owner's own sites, **When** a member signs in, **Then** no "allow this site?" screen is shown (they
   are the owner's own sites); any later outside site would show it.
3. **Given** a site's secret is changed by the owner, **When** the site uses the old secret, **Then** it is refused.

---

### User Story 4 - Blocking, deleting and signing out reach every site (Priority: P2)

When the owner blocks an account, or a member deletes theirs, no site can sign them in again. When a member signs out
on another site, they choose whether to sign out of the main site too.

**Why this priority**: one account means one place to stop it.

**Independent Test**: block a test account; a sign-in through the test site is refused, and the test site's existing
session ends at its next check (spec 007 of the community site sets that check).

**Acceptance Scenarios**:

1. **Given** a blocked or deleted account, **When** any site asks to sign it in, **Then** it is refused.
2. **Given** a member signs out on another site, **When** the main site's sign-out screen opens, **Then** it asks
   "also sign out of Malay Online Classes?" in the member's language.
3. **Given** a member in the 30-day deletion grace period, **When** they sign in through another site, **Then** the
   deletion is cancelled as it is on the main site today, and they are told so.

### Edge Cases

- The main site is down: other sites can't start a new sign-in and show their own "sign-in is not available right
  now" message; members already signed in there carry on (their own sessions).
- A member signs in with Google whose email Google did not verify: no account is joined by that email (as today).
- The requesting site's page is in Hindi: the main-site screens (email, code, 2FA, sign-out) open in Hindi too.
- A member blocks third-party cookies or uses in-app browsers (WhatsApp, Instagram): the flow uses whole-page
  redirects only, never hidden frames, so it still works.
- Two sign-ins at once in two tabs: each completes or fails on its own; a used one-time code can't be used again.
- A member changes their email on the main site: other sites keep the same account number and receive the new
  email at the next sign-in.
- A member's Google account has a different email from their existing code or password account: Google makes a
  second account, as on the main site today (this slice changes nothing about it).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The main site MUST act as an OpenID Connect sign-in provider for registered sites, using the sign-in
  library already installed, with its discovery and key addresses public.
- **FR-002**: Sites MUST be registered by the owner (Django admin or a management command), each with its name,
  allowed return addresses (exact addresses, no wildcards) and a secret; the community site MUST be registered for
  `https://community.malayonlineclasses.in` (and its local development address).
- **FR-003**: The owner's own sites MUST skip the "allow this site?" screen; any other site MUST show it.
- **FR-004**: A request that names Google (an agreed hint from the requesting site) MUST send a member who is not
  signed in straight on to Google, with no main-site screen to read or fill in (at most a moment of "Opening
  Google…": the same Google start as the main site's own button, so staff 2FA and account joining keep working;
  research R3), and back to the requesting site after Google.
- **FR-005**: Without that hint, a member who is not signed in MUST see the main site's sign-in page in a plain form
  (no site menus) naming both the main site and the requesting site, with Google and email, in the requesting
  site's language.
- **FR-006**: Email sign-in MUST offer the 6-digit code with no password (Q1), on the main site and from other sites
  (Q4), and a password for members who have one, with the same limits, messages and enumeration protection as the
  main site's sign-in today. Sign-up MUST need only name, email and the terms tick; a password is optional.
- **FR-007**: Staff accounts MUST pass 2FA before any site receives their identity.
- **FR-008**: Each site MUST receive only: the account's permanent number (never reused, never the email), the email
  and whether it is verified, the name, the photo address, and the preferred language. Nothing about courses,
  roles or progress.
- **FR-009**: Blocked, deleted and not-yet-verified accounts MUST NOT be signed in to any site.
- **FR-010**: Signing out from another site MUST offer to sign out of the main site too.
- **FR-011**: The signing keys MUST be kept as secrets outside git, with a way to add a new key before removing the
  old one (the library supports several keys with dates).
- **FR-012**: The reverse proxy MUST route the provider's addresses (`/.well-known/openid-configuration`,
  `/.well-known/jwks.json`, `/identity/…`) to the API, and they MUST NOT be cached by Cloudflare.
- **FR-013**: Every sign-in through another site MUST be logged (which site, which account, success or refusal),
  never with codes, tokens or secrets.
- **FR-014**: The terms and privacy pages MUST carry the approved line (Q3) in English and Hindi.
- **FR-015**: Apart from the email code and the optional password (Q4), nothing about the main site's own sign-in,
  sessions, 2FA, deletion or Google setup may change for its own members.

### Key Entities

- **Allowed site** (the library's *client*): name, return addresses, secret, whether the consent screen is skipped.
- **Shared account**: the main site's existing user; its permanent number is what other sites store.
- **Signing key**: a private key with dates, held as a secret.

## Success Criteria *(mandatory)*

- **SC-001**: From an allowed site, a member signed in nowhere completes Google sign-in with one choice in Google's
  chooser and no main-site screen to read or fill in (checked on an Android phone in Chrome and in WhatsApp's in-app browser).
- **SC-002**: A member already signed in on the main site is signed in on an allowed site in under 3 seconds with no
  input.
- **SC-003**: The same person gets the same account number on every site and every sign-in, by Google or email.
- **SC-004**: Unregistered sites and return addresses are refused in 100% of the tests; a site's answer holds only the
  FR-008 facts.
- **SC-005**: A blocked account can't sign in on any site; the main site's existing test suite passes, changed only
  where sign-up no longer requires a password (Q4).

## Assumptions

- The community site is on another subdomain of the same domain and both run on the owner's server; the main site's
  Google sign-in setup stays the only one (other sites need no Google keys).
- The library's provider is used as shipped; anything it doesn't do is added in the site's own adapters, not by
  changing the library.
- Story Studio and later sites register the same way; each needs only its return address and a secret.
