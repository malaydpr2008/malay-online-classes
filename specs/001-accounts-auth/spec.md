# Feature Specification: Accounts & Authentication (Slice 001)

**Feature Branch**: `001-accounts-auth`

**Created**: 2026-11-02

**Status**: Draft

**Input**: User description: "Slice 001 · Accounts & auth — users can sign up or sign in with email, Google or Facebook, and roles exist. Scope: email verification by code, password reset, social login, profile (name, phone, language, avatar), `/me` settings, connected accounts, data export/delete request, seeded role groups, staff TOTP 2FA, admin login protection, audit of staff logins, consent record at signup. Out: institute student accounts (slice 011). Acceptance: E2E sign-up and sign-in with email, mocked social flows in tests, staff without 2FA cannot reach admin." (see `docs/08-slice-roadmap.md` § 001)

## User Scenarios & Testing *(mandatory)*

Actors:
- **Visitor:** not signed in. Can still watch and read everything (courses are free and need no account).
- **Learner:** any signed-in user.
- **Staff member:** a user holding any staff role.
- **Admin:** Super Admin or Admin role.

### User Story 1 - Sign up and sign in with email (Priority: P1)

A Visitor creates an account with their email and a password. They confirm the email by typing a
6-digit code sent to them, and are then signed in. Later they can sign in again, sign out, and
reset a forgotten password with an emailed code. Every screen works in English and Hindi.

**Why this priority**: an account is the entry point for everything personal (progress, comments, likes, the student portal). Email works for everyone, with no third-party setup.

**Independent Test**: from a fresh browser, sign up with a new email, enter the received code, land signed in; sign out; sign in again; reset the password and sign in with the new one.

**Acceptance Scenarios**:

1. **Given** a Visitor on the sign-up page, **When** they submit a valid email, a password meeting the policy, their name and acceptance of the terms and privacy notice, **Then** a 6-digit code is emailed within 1 minute and they see a "check your email" step.
2. **Given** the code step, **When** they enter the correct code within 15 minutes, **Then** the email is marked verified, they are signed in, and they return to the page they started from (or home).
3. **Given** a wrong or expired code, **When** it is submitted, **Then** an error in the current language explains it; they can request a new code (at most once per minute). After 5 wrong attempts, the code is invalidated.
4. **Given** a verified account, **When** the user signs in with the right email (any letter case) and password, **Then** they are signed in. With wrong credentials they see one generic error that doesn't reveal whether the email exists.
5. **Given** a signed-in user, **When** they sign out, **Then** the session ends on that device and the header shows "Sign in" again.
6. **Given** a user who forgot their password, **When** they request a reset, **Then** a code is emailed (the same response is shown whether or not the email exists). With a valid code they set a new password, all their other sessions are signed out, and they are signed in.
7. **Given** an email that is already registered, **When** someone tries to sign up with it, **Then** no second account is created and the owner gets an email notice. The form shows the same "check your email" step (no account enumeration).

---

### User Story 2 - Sign in with Google or Facebook (Priority: P1)

A Visitor chooses "Continue with Google" or "Continue with Facebook", approves on the provider's
page, and returns signed in. A first-time social sign-in creates an account using the provider's
verified email and name. If an account with that verified email already exists, the social login
is linked to it instead of creating a duplicate.

**Why this priority**: the user explicitly asked for Google and Facebook sign-in. Social sign-in is the fastest path for most learners on phones.

**Independent Test**: with the providers mocked in tests (and real apps configured in dev), complete each provider flow for a new user, for an existing email-registered user (linking), and with a cancelled consent.

**Acceptance Scenarios**:

1. **Given** a new Visitor, **When** they complete Google sign-in, **Then** an account is created with the verified Google email and name, consent is recorded, and they are signed in.
2. **Given** an existing email account, **When** the same person signs in with Google or Facebook using that verified email, **Then** the provider is linked to the existing account (no duplicate) and they are signed in.
3. **Given** a Facebook sign-in that returns no email (the user hid it), **When** they come back, **Then** they are asked to enter and verify an email before the account is created.
4. **Given** the user cancels on the provider's page or the provider fails, **When** they return, **Then** they see a friendly message and can try again or use email.
5. **Given** an account created via a social provider (no password yet), **When** the user wants a password, **Then** they can set one from settings, after verifying a code sent to their email.

---

### User Story 3 - Profile and account settings (Priority: P2)

A Learner opens "My account" (`/me`) to edit their name, phone (optional), preferred language and
avatar; change or set their password; and see and manage their connected sign-in methods. Their
preferred language is used when they open the site's home page.

**Why this priority**: needed for a complete, trustworthy account experience. It isn't needed to sign in, so it comes after US1 and US2.

**Independent Test**: sign in, change each profile field, upload and remove an avatar, change the password, connect and disconnect a provider, and verify that everything persists after reload and on another device.

**Acceptance Scenarios**:

1. **Given** a signed-in Learner on `/me`, **When** they change their name, phone (international format) or preferred language and save, **Then** the change persists and a confirmation is shown in the chosen language.
2. **Given** a Learner whose preferred language is Hindi, **When** they open the site root after signing in, **Then** they land on the Hindi site.
3. **Given** a Learner uploading an avatar, **When** the image is JPG, PNG or WebP ≤ 2 MB, **Then** it is shown cropped square in the header menu and on `/me`. Other files are rejected with a clear message. They can remove the avatar.
4. **Given** a Learner with two sign-in methods, **When** they disconnect one, **Then** it is removed. **Given** only one sign-in method is left, **Then** disconnecting it is blocked, with an explanation that they would lose access.
5. **Given** a signed-in Learner, **When** they change their password (entering the current one), **Then** other sessions are signed out and they stay signed in on this device.
6. **Given** a Visitor (not signed in), **When** they open `/me`, **Then** they are sent to sign in and returned to `/me` afterwards.

---

### User Story 4 - Roles and staff security (Priority: P2)

The roles from `docs/04-roles-permissions.md` exist from the first deployment. An Admin assigns or
removes roles for any user in the admin area. Anyone holding a staff role must set up an
authenticator app (TOTP two-factor) before they can use the admin area. Staff sign-ins and role
changes are recorded in an audit log.

**Why this priority**: the constitution requires least privilege and 2FA for staff, and later slices (CMS, institute) depend on roles. It isn't a learner-facing flow, so it's P2.

**Independent Test**: create a user, give them the Content Editor role, try to open the admin area (they're forced to set up 2FA), complete setup with an authenticator code, open the admin area, then see the role change and the login in the audit log.

**Acceptance Scenarios**:

1. **Given** a fresh database, **When** migrations run, **Then** these role groups exist: Super Admin, Admin, Content Editor, Reviewer, Instructor, Front Desk, Accountant, Teacher, Student.
2. **Given** an Admin in the admin area, **When** they assign or remove a role, **Then** it takes effect immediately and the change is audit-logged (who, whom, which role, when). Only a Super Admin can grant or remove the Super Admin role.
3. **Given** a staff member without 2FA, **When** they try to open any admin page, **Then** they are redirected to 2FA setup and cannot see admin data until setup is complete.
4. **Given** 2FA setup, **When** the staff member scans the QR code and enters a valid code, **Then** 2FA is enabled and 10 one-time recovery codes are shown once.
5. **Given** a staff member with 2FA, **When** they sign in, **Then** they must enter a current authenticator code (or a recovery code) before reaching any admin page.
6. **Given** a staff sign-in or a failed staff sign-in, **When** it happens, **Then** an audit entry records the user, time, IP address, user agent and outcome.
7. **Given** a staff session idle for 12 hours, **When** they return, **Then** they must sign in again.

---

### User Story 5 - Consent, data export and account deletion (Priority: P3)

At sign-up, the user's acceptance of the terms and privacy notice is recorded, with the document
versions. From `/me`, a Learner can download a copy of their personal data and can request
account deletion. Deletion takes effect after a 30-day grace period, during which signing in
cancels it.

**Why this priority**: DPDP (constitution VI) requires consent records and the rights to access and erasure. Few users will use export or delete early, so it's P3.

**Independent Test**: sign up and check the consent record; request an export and open the file; request deletion, sign in within the grace period to cancel it; request again and run the scheduled purge after the grace period to confirm the account is gone.

**Acceptance Scenarios**:

1. **Given** any sign-up (email or social), **When** the account is created, **Then** a consent record stores the purpose, terms version, privacy-notice version, time and IP address.
2. **Given** a signed-in Learner, **When** they request a data export, **Then** within 1 minute they can download a machine-readable file with their profile, sign-in methods (no secrets), consent records and role names.
3. **Given** a Learner who requests deletion and confirms with their password or an emailed code, **Then** they are signed out, the account is deactivated, and an email confirms the date it will be deleted (30 days later).
4. **Given** a deactivated account within the grace period, **When** the owner signs in, **Then** the deletion is cancelled and the account is reactivated (with a notice).
5. **Given** the grace period has passed, **When** the daily cleanup runs, **Then** the account's personal data and sign-in methods are permanently removed. Staff accounts can't self-delete; an Admin must remove their roles first.

---

### Edge Cases

- Sign-up with an email differing only in case from an existing one is treated as the same email (already enforced by the user model).
- **Too many attempts:** more than 10 failed sign-ins for one email in 15 minutes, or 30 from one IP in 15 minutes, temporarily locks further attempts and shows a "try again later" message. The same limit applies to code requests.
- **Unverified account:** a user who signed up but never entered the code can sign in only to finish verification. Unverified accounts older than 7 days are cleaned up.
- **Same email on Google and Facebook:** both link to the one account.
- **Provider email not verified:** a social provider that says its email is not verified doesn't auto-link; the user verifies by code first.
- **Signed in elsewhere:** a deactivated (pending-deletion) account signing in through a social provider also cancels the deletion.
- **Lost authenticator:** a staff member who loses their authenticator uses a recovery code. An Admin can reset another staff member's 2FA (audit-logged); the staff member must set it up again on their next visit.
- **Email failure:** if the email provider is down, sign-up shows a retryable error, and the code can be resent once email is back.
- **Language:** the language of system emails follows the user's preferred language, or the page language at sign-up.
- **Session and language:** the session survives switching language. Signing in on `/hi/...` returns to `/hi/...`.
- **Avatar files:** malformed images and images larger than 4000 × 4000 px are rejected.
- **Minors:** they create and use accounts exactly like adults, by the Maintainer's decision (see Assumptions).

## Requirements *(mandatory)*

### Functional Requirements

**Sign-up, sign-in, sessions**
- **FR-001**: Visitors MUST be able to create an account with email, password and name, accepting the terms and privacy notice.
- **FR-002**: Email ownership MUST be verified by a 6-digit code, valid 15 minutes, with at most 5 attempts and one resend per minute.
- **FR-003**: Passwords MUST be at least 10 characters, not too similar to the email or name, and not a common password.
- **FR-004**: Users MUST be able to sign in with email and password, sign out, and reset a forgotten password by emailed code. Resetting or changing the password MUST sign out the user's other sessions.
- **FR-005**: Authentication responses MUST NOT reveal whether an email is registered (sign-up, sign-in and reset all behave the same).
- **FR-006**: The same accounts and sessions MUST work for the website (cookie session) and, later, the mobile app (token session) through one documented API.
- **FR-007**: Repeated failed attempts MUST be rate-limited per email and per IP as described in the edge cases.

**Social sign-in**
- **FR-008**: Users MUST be able to sign in with Google and with Facebook.
- **FR-009**: A social sign-in with a verified email matching an existing account MUST link to that account. Otherwise a new account is created. A missing or unverified email MUST be verified by code first.
- **FR-010**: Users MUST be able to see, connect and disconnect sign-in methods, but MUST NOT be able to remove their last remaining one.

**Profile & settings**
- **FR-011**: Users MUST be able to view and edit their name, optional phone (international format), preferred language (English/Hindi) and avatar (JPG, PNG or WebP, ≤ 2 MB, stored square).
- **FR-012**: The preferred language MUST decide where a signed-in user lands when they open the site root. Explicit language links still win.
- **FR-013**: The header MUST show the signed-in state (avatar or initials, menu with "My account" and "Sign out") in both languages.

**Roles & staff security**
- **FR-014**: The roles listed in US4 MUST exist from the first migration, with the permissions described in `docs/04-roles-permissions.md` as far as the related features exist.
- **FR-015**: Only Admins MAY assign roles. Only a Super Admin MAY grant or revoke Super Admin.
- **FR-016**: Users holding any staff role MUST complete TOTP two-factor setup before accessing any admin area, and MUST pass a 2FA challenge on each sign-in. Ten single-use recovery codes MUST be issued at setup.
- **FR-017**: An Admin MUST be able to reset another user's 2FA.
- **FR-018**: Staff sign-ins (success and failure), role changes, 2FA setup, 2FA resets, and account deletion requests and completions MUST be recorded in an audit log that Admins can read and nobody can edit.
- **FR-019**: Staff sessions MUST expire after 12 hours of inactivity. Learner sessions last 30 days, renewed on activity.

**Privacy (DPDP)**
- **FR-020**: Every account creation MUST store a consent record (purpose, terms version, privacy-notice version, timestamp, IP address).
- **FR-021**: Users MUST be able to download their personal data in a machine-readable format.
- **FR-022**: Users MUST be able to request account deletion. The account is deactivated immediately and permanently purged after 30 days unless the owner signs in again. Staff with roles cannot self-delete.
- **FR-023**: Terms and privacy pages MUST exist (placeholder text, versioned) and be linked from sign-up and the footer in both languages.

**Experience & quality**
- **FR-024**: All account pages and emails MUST be available in English and Hindi, meet WCAG 2.2 AA (labels, errors announced, keyboard flow), and work at 360 px.
- **FR-025**: Account pages MUST NOT add JavaScript to pages that don't need it: the home page stays within the 150 KB budget, and signed-in state in the header must not cost anonymous visitors more than a small client island.
- **FR-026**: The "coming soon" placeholders for `/auth/login` and `/me/learning` MUST be replaced. `/me/learning` remains "coming soon" until slice 005, but requires sign-in.

### Key Entities

- **User account** (exists from slice 000): email login, name, phone, preferred language, and now **avatar**, **email-verified** state, **deactivated / scheduled-deletion date**.
- **Sign-in method (social account)**: provider (Google/Facebook), provider user id, email reported by the provider, linked to one user.
- **Email address record**: email, verified flag, primary flag (supports changing email later).
- **Role**: named group of permissions (9 seeded roles); a user may hold several.
- **Two-factor authenticator**: TOTP secret (stored encrypted), activation date, last-used time, recovery codes (hashed, single-use).
- **Consent record**: user, purpose, terms version, privacy version, timestamp, IP address.
- **Audit entry**: actor, action, target, time, IP address, user agent, outcome. Append-only.
- **Data export**: a generated file per request, available to its owner for a limited time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new learner completes email sign-up, including entering the code, in under 2 minutes; social sign-up in under 30 seconds.
- **SC-002**: Verification and reset emails arrive within 1 minute in at least 95% of attempts (in the dev mail catcher: always under 10 s).
- **SC-003**: 100% of attempts by a staff member without 2FA to reach admin pages are blocked (automated tests cover every admin entry point).
- **SC-004**: Automated tests prove there is no account enumeration: identical responses for existing and non-existing emails on sign-up, sign-in failure and reset.
- **SC-005**: All account screens score 100 on automated accessibility checks in both languages and both themes, and the home page stays within the existing performance budgets (JS ≤ 150 KB, CLS ≤ 0.1, LCP ≤ 2.0 s).
- **SC-006**: A data export is available within 1 minute of the request; a deletion request purges the account within 24 hours after the 30-day grace period ends.
- **SC-007**: Social sign-in flows (new user, linking, cancelled, missing email) pass in automated tests with mocked providers, and manually with the real Google and Facebook apps in dev.

## Assumptions

- **Minors:** by the Maintainer's decision (2026-11-02), there is **no age check**; under-18 users create and use accounts exactly like adults. **Risk:** India's DPDP Act 2023 requires verifiable parental consent for processing children's data. The privacy notice and this decision should be reviewed by a legal adviser before public launch. The consent record captures notice versions, so a later change can be applied to existing accounts.
- **Phone or WhatsApp OTP sign-in** is out of scope; it's planned as a later slice once an SMS/WhatsApp provider is chosen. The phone stays an optional profile field.
- **Email delivery:** dev uses a local mail catcher (no real emails). Production uses an SMTP provider chosen in slice 014. Templates exist in both languages.
- **Social apps:** the Maintainer creates the Google OAuth client and the Meta (Facebook) app and supplies their keys in `.env`. Automated tests never call the real providers.
- **Admin area:** in this slice, the admin area is Django's built-in admin. The same 2FA and role rules apply automatically to the Wagtail admin when it arrives in slice 002.
- **Avatars** are stored on the existing media volume. Public avatar URLs are acceptable (low sensitivity).
- **Terms and privacy texts** are placeholders written for this project, marked "draft", and versioned (`v0.1`). Final legal text is supplied by the Maintainer before launch.
- **Out of scope:** institute student accounts and invitations (slice 011), anonymous-progress merge on sign-in (slice 005), comments and likes (slice 006).

## Clarifications

### Session 2026-11-02
- Q: How should accounts for under-18 users be handled (DPDP parental consent)? → A: Treat minors exactly like adults (no age check). Legal-review risk recorded in Assumptions.
- Q: Should phone or WhatsApp OTP sign-in be part of this slice? → A: No. It's a later slice; phone stays an optional profile field.
