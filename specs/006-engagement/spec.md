# Feature Specification: Engagement (Slice 006)

**Feature Branch**: `006-engagement`

**Created**: 2026-11-05

**Status**: Implemented

**Input**: User description: "Slice 006 · Engagement. Scope: generic likes (threshold display from SiteSettings), comments with replies, edit window, report, pin, instructor badge, rate limits, profanity auto-flag, moderation queue in admin, notification to the instructor on a new comment. Acceptance: the like count is hidden at 24 and shown at 25, comments are visible to anonymous users, and a reported comment appears in the queue. Constraints: see constitution I–IX." (see `docs/08-slice-roadmap.md` § 006, `docs/02-course-structure.md` §§ 3, 4, 6, `docs/03-domain-model.md`, `docs/04-roles-permissions.md`)

## Clarifications

### Session 2026-11-05

- Q: When a comment contains a listed word, does it stay public until reviewed? → A: No. It waits hidden, visible only to its author as "awaiting review", until a moderator approves it.
- Q: Is pre-moderation of accounts under 24 hours old on or off by default? → A: Off. It is an on/off choice in site settings.
- Q: Do enough reports hide a comment before review? → A: No, never. Reports only add it to the queue and raise its count, so reporting can't be used to silence someone.
- Q: Which name is public on a comment? → A: First name + last initial ("Priya S."); "Learner" when the profile has no name. A user linked to the course's instructor shows the instructor's public name.

## User Scenarios & Testing *(mandatory)*

Actors:
- **Visitor:** anyone not signed in. Can read comments and see public like counts; can't write.
- **Learner:** any signed-in user. Can like, comment, reply, report; can edit and delete their own comments.
- **Instructor:** a Learner whose account is linked to an instructor of the course. Moderates comments on their own courses only.
- **Moderator:** a user with the Reviewer, Admin or Super Admin role. Works the moderation queue for all content.

"Content" in this slice means courses (including masterclasses) and lessons.

### User Story 1 - A learner likes a course or lesson, and popular content shows its count (Priority: P1)

A Learner enjoys a lesson and presses Like. The button shows at once that they liked it, on any device, and pressing again removes the like. A small count appears next to the button, on the course page and on course cards, only once the content has at least 25 likes. Below that, nobody sees a number, so new content never looks unpopular.

**Why this priority**: it holds the slice's first acceptance criterion, and it is the smallest useful engagement feature.

**Independent Test**: give a course 24 likes and confirm no surface or API response reveals a count, even to the person who gave the 24th like. Add one more and confirm 25 appears on the course page and the course card. Change the threshold in admin and confirm the display follows.

**Acceptance Scenarios**:

1. **Given** content with 24 likes and the threshold at 25, **When** anyone views it or reads it through the API, **Then** no number is shown or returned.
2. **Given** content with 25 likes, **When** anyone views its page, **Then** "25" is shown.
3. **Given** content with 25 likes, **When** a Learner removes their like, **Then** the number disappears for them at once and for others on their next load.
4. **Given** a Learner has liked content, **When** they open it on another device or in the other language, **Then** it shows as liked.
5. **Given** a Learner, **When** they press Like repeatedly or in two tabs, **Then** they hold at most one like, and the final state matches their last press.
6. **Given** a Visitor, **When** they press Like, **Then** they go to sign-in and return to the same page with the like applied, as Save works; no like is kept for a Visitor who doesn't sign in.
7. **Given** an admin sets the threshold to another value, **When** the content is next read, **Then** the new threshold applies everywhere without a deployment.

---

### User Story 2 - Everyone can read the discussion, and learners can join it (Priority: P1)

Below a course page, a lesson and a masterclass there is a Comments section that anyone can read, in either language, without signing in. A Learner writes a comment or replies to one. Replies form one level under a comment, and replying to a reply stays in the same thread. For 15 minutes the author can correct their comment; they can delete it at any time.

**Why this priority**: it holds the second acceptance criterion and is the centre of the slice.

**Independent Test**: as a Visitor, open a lesson with comments and read them. Sign in, post a comment and a reply, edit within the window, try again after it, and delete.

**Acceptance Scenarios**:

1. **Given** a Visitor on content with comments, **When** the section loads, **Then** comments and replies are shown with author name, relative date and "edited" where applicable, and the form is replaced by a sign-in invitation.
2. **Given** a Learner, **When** they post a comment, **Then** it appears at the top of the non-pinned comments without a page reload, and others see it on their next load.
3. **Given** a comment or a reply, **When** a Learner replies, **Then** the reply appears under the top-level comment, so threads are never deeper than two levels.
4. **Given** a comment less than 15 minutes old, **When** its author edits it, **Then** the text changes and it is labelled "edited"; after 15 minutes the server refuses and the edit control is gone.
5. **Given** the author's own comment, **When** they delete it, **Then** it disappears; if it has visible replies, a "Comment deleted" placeholder keeps the thread readable.
6. **Given** a lesson with comments turned off, **When** anyone opens it, **Then** existing comments can still be read and the form says comments are closed.
7. **Given** a Learner who posts more than 5 comments or replies in a minute, **When** they submit again, **Then** the post is refused with a clear message and what they typed stays in the form.
8. **Given** the Hindi and English versions of a lesson, **When** either is opened, **Then** both show the same discussion and like state.

---

### User Story 3 - A learner reports a comment, and a moderator deals with it (Priority: P1)

A Learner sees an abusive comment and reports it, choosing a reason. A moderator opens the queue in the admin, sees the comment with its context, reasons and author, and approves or hides it. Words on the site's profanity list (English and Hindi) put a comment in the same queue automatically.

**Why this priority**: it holds the third acceptance criterion. Open comments on a site used by young learners can't ship without it.

**Independent Test**: report a comment as one Learner and confirm it appears in the queue for a Reviewer, with reason and link. Approve it and confirm it leaves the queue. Post text containing a listed word and confirm it arrives flagged. Confirm a Content Editor can't open the queue.

**Acceptance Scenarios**:

1. **Given** a Learner viewing someone else's comment, **When** they report it with a reason, **Then** they see confirmation, and the comment appears in the queue.
2. **Given** a Learner has already reported a comment, **When** they try again, **Then** no second report is recorded and the comment shows as already reported to them.
3. **Given** a comment containing a listed word in English, Devanagari or romanised Hindi, including capitalisation and simple spacing or symbol tricks, **When** it is posted or edited, **Then** it waits hidden, its author sees it marked "awaiting review", and it enters the queue marked "profanity" with the matched words shown to the moderator.
4. **Given** an item in the queue, **When** a moderator approves it, **Then** it leaves the queue, is publicly visible, and earlier reports on it are closed.
5. **Given** an item in the queue, **When** a moderator hides it, **Then** it leaves public view at once, its author sees it marked as removed, and earlier reports are closed.
6. **Given** a moderation action, **When** it completes, **Then** who did what and when is in the audit log.
7. **Given** a user without a moderation role, **When** they open the queue or call its actions, **Then** access is refused, under the same staff 2FA policy as the rest of the admin.
8. **Given** an admin, **When** they edit the profanity list, **Then** new comments are checked against the new list without a deployment.
9. **Given** an account under 24 hours old, **When** it posts while pre-moderation is on (it is off by default), **Then** the comment waits hidden in the queue and its author sees it marked "awaiting review".
10. **Given** several different Learners report one comment, **When** further reports arrive, **Then** the queue shows the count and the comment stays public until a moderator acts.

---

### User Story 4 - The instructor hears about comments and answers with authority (Priority: P2)

An instructor gets an email when someone comments on their course. They open the discussion, reply, and their name carries an Instructor badge. They mark a good reply as "Instructor answer" and pin the most useful comment to the top.

**Why this priority**: it makes discussions useful, but comments work without it.

**Independent Test**: link a staff account to a course's instructor, post a comment as a Learner, and confirm the email arrives with a working link in the instructor's language. Reply, pin and mark an answer as the instructor, then confirm the same controls are refused on a course they don't teach.

**Acceptance Scenarios**:

1. **Given** a course with a linked instructor account, **When** a Learner's comment or reply becomes publicly visible, **Then** the instructor is emailed once, in their language, with the excerpt and a link to it.
2. **Given** the instructor comments on their own course, **When** it is posted, **Then** they get no email, and the comment shows the Instructor badge wherever it appears.
3. **Given** a course with no linked instructor account, **When** a comment is posted, **Then** nothing is sent and posting is unaffected.
4. **Given** the email service is down, **When** a comment is posted, **Then** the comment still succeeds and the email is retried.
5. **Given** a course's instructor or a Moderator, **When** they pin a top-level comment, **Then** it is shown first, replacing any earlier pin on that content; unpinning returns it to its place.
6. **Given** a course's instructor or a Moderator, **When** they mark a comment or reply as "Instructor answer", **Then** it carries that label for everyone until unmarked.
7. **Given** a course's instructor, **When** they hide a comment on their course, **Then** it behaves as a moderator hide; on another course the server refuses it.
8. **Given** an Instructor signed in without a 2FA code used this session, **When** they use any of these moderation controls, **Then** they are asked to complete 2FA first. Commenting and replying need no 2FA.

---

### Edge Cases

- **Double submission:** pressing Post twice, or a retry after a lost response, creates one comment: identical text from the same author on the same content within 60 seconds returns the existing comment.
- **Empty or long text:** whitespace-only text is refused; the limit is 2,000 characters, with a visible counter near it.
- **Text safety:** comments are plain text. Markup is shown literally and web addresses are not clickable, which removes the reward for link spam.
- **Unpublished content:** while content isn't public, its comments and likes can't be read or added, and are kept. They return if it is republished. Deleted content loses them, and open queue items for it close.
- **Lesson moved or renamed:** comments and likes stay with the lesson.
- **Parent removed while replying:** the reply is refused with a clear message.
- **Replying to a hidden comment:** not possible; visible replies under a later hidden comment stay, below a "Comment removed" placeholder.
- **Reporting:** a Learner can't report their own comment. A deleted comment can't be reported, and its open queue item closes.
- **Moderator conflict:** two moderators act on one item: the first action stands, and the second is told it was already handled.
- **Edit of a reviewed comment:** an edit inside the window rechecks the text, so an approved comment can return to the queue.
- **Account deletion requested:** the user's comments are hidden from the start of the grace period and return if the request is cancelled. On purge, comments, likes and reports are removed; a comment with visible replies leaves a placeholder.
- **Data export:** a user's comments, likes and reports are in their export.
- **Long threads:** comments load 20 at a time with "Load more"; a page never loads the full discussion up front. Replies beyond the first 3 load on request.
- **Slow comments service:** if comments fail to load, the rest of the page and lesson playback are unaffected, and the section offers Retry.
- **Video keeps playing:** posting, liking or loading more on a lesson page never interrupts playback or the saved position.
- **Threshold of 0 or 1:** a threshold of 0 is refused in admin; 1 shows every count from the first like.

## Requirements *(mandatory)*

### Functional Requirements

**Likes**

- **FR-001**: Learners MUST be able to like and unlike any course or lesson, with at most one like per user per piece of content, shared across its language versions.
- **FR-002**: The server MUST withhold a like count below the threshold from all public responses and return it at or above the threshold. The UI never decides this (constitution I).
- **FR-003**: The threshold MUST be set in site settings, defaulting to 25; the existing setting (default 10, described as highlighting comments) is corrected, and an unchanged value of 10 moves to 25.
- **FR-004**: Learners MUST always see their own like state. A Visitor's press survives only for the sign-in round trip, in that browser tab.
- **FR-005**: The like count MUST appear on course cards, the course landing page, the lesson page and the masterclass page when at or above the threshold. Cards and other cached surfaces MAY lag behind the true count by up to 1 hour. The button's own display is current.

**Comments**

- **FR-006**: Anyone MUST be able to read visible comments on public content without signing in.
- **FR-007**: Learners MUST be able to post comments and replies, limited to two levels; a reply to a reply joins the same top-level comment.
- **FR-008**: Comments MUST be plain text of 1–2,000 characters, with no clickable links.
- **FR-009**: Authors MUST be able to edit a comment for 15 minutes from posting (server enforced), with an "edited" label, and delete it at any time.
- **FR-010**: Order MUST be: pinned comment, then newest first; replies oldest first. Loading is in pages of 20, with the 3 earliest replies shown per comment and the rest on request.
- **FR-011**: Each comment MUST show the author's public name, an initial in place of a photo (profile photos are not published), relative date in the page language, and any badges. The public name is first name + last initial ("Priya S."), or "Learner" when the profile has no name; a user linked to the course's instructor shows the instructor's public name. Responses MUST NOT expose the full profile name, email, phone or other account details.
- **FR-012**: A lesson's or course's "allow comments" setting (default on) MUST stop new comments when off, and existing ones stay readable. Courses gain this setting; lessons already have it.
- **FR-013**: Courses, lessons and masterclasses MUST show the discussion, with the total visible count in its heading. The mobile lesson has a Comments tab. A masterclass page uses its course's discussion and like, so its catalog card count is right.
- **FR-014**: Writes MUST be limited: 5 comments or replies per user per minute (server enforced), 10 reports per user per hour, and likes at a limit normal use never reaches.

**Reports and moderation**

- **FR-015**: Learners MUST be able to report another person's comment once, with a reason (spam, abuse or harassment, inappropriate for learners, other) and an optional note of up to 300 characters.
- **FR-016**: The system MUST hold a comment for review, hidden from everyone but its author, when it matches on create or edit. It checks against an admin-editable profanity list covering English, Devanagari Hindi and romanised Hindi, ignoring case and simple spacing or symbol tricks, and matching whole words so harmless words aren't caught. A small starter list MUST ship with the product.
- **FR-017**: A queue in the admin MUST list comments needing review (reported, flagged or held), oldest first, filterable by reason, showing text, author, age, report count and reasons, matched words, and a link to the content. The admin menu MUST show the open count.
- **FR-018**: Moderators MUST be able to approve or hide an item, singly or in bulk, and restore a hidden comment. Each action closes the item's open reports and is audit-logged.
- **FR-019**: Access MUST follow `docs/04-roles-permissions.md`: Super Admin, Admin and Reviewer use the queue, under the staff 2FA policy. Content Editors don't. Instructors moderate only their own courses, from the discussion on the site.
- **FR-020**: Authors MUST see their own held comment marked "awaiting review" and their own hidden comment marked "removed"; nobody else sees either, apart from staff in the queue and the placeholder in FR-021.
- **FR-021**: A deleted, held or hidden comment with visible replies MUST leave a placeholder without its text or author.
- **FR-022**: Site settings MUST include pre-moderation for accounts under 24 hours old, as an on/off choice, off by default.

**Instructor tools**

- **FR-023**: A comment by a user linked to one of the course's instructors MUST show an Instructor badge, derived at read time so it follows changes to the course's instructors.
- **FR-024**: Instructors of the course and Moderators MUST be able to pin one top-level comment per piece of content, mark any comment as "Instructor answer", and hide comments. These actions need the staff 2FA policy.
- **FR-025**: When a comment becomes publicly visible, each linked instructor account of the course MUST be emailed unless they wrote it: one email per comment, in their language, with an excerpt and a direct link. Sending happens in the background and never blocks or fails the post. A held comment is notified only once approved.

**Privacy and platform**

- **FR-026**: A user's comments, likes and reports MUST be in their data export and handled on deletion as described under Edge Cases.
- **FR-027**: Every learner and instructor capability MUST be available through the documented API, for the future mobile app. The moderation queue is an admin screen.
- **FR-028**: All new interface text and emails MUST exist in English and Hindi, and user-written comments are shown as written, not translated.
- **FR-029**: The discussion and like controls MUST meet WCAG 2.2 AA: keyboard use, labelled controls, announcing results to screen readers.
- **FR-030**: Public pages MUST remain cached, and the engagement code MUST load only on the pages that use it, keeping the existing performance budgets.
- **FR-031**: The design MUST allow other content kinds to be added later (questions in slice 007) without changing existing records.

### Key Entities

- **Like**: one user + one piece of content (language-independent) + when.
- **Comment**: author, content it belongs to, optional parent comment, text, state (visible, held, hidden, deleted), pinned, instructor answer, edited time, flagged words.
- **Report**: comment, reporter, reason, optional note, when, and whether it is open or closed. One per reporter per comment.
- **Profanity list**: admin-edited words and phrases, read when checking comments.
- **Site settings (extended)**: like threshold (corrected), pre-moderation choice, profanity list.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At 24 likes no public surface or API response reveals a count; at 25 every listed surface shows it (the catalog card within 1 hour).
- **SC-002**: A Visitor can read comments on all three page types in both languages with no account.
- **SC-003**: A reported comment appears in the queue within 5 seconds of being reported, and a hidden one leaves public view on the next load.
- **SC-004**: A Learner can post a comment in under 30 seconds from opening the section, on a mid-range phone.
- **SC-005**: Listed words are flagged in 100% of a test set covering English, Devanagari and romanised spellings with tricks, and none of a test set of harmless near-matches is flagged.
- **SC-006**: Home and catalog pages stay within the existing budgets (first-load JS, LCP ≤ 2.0 s, CLS ≤ 0.1), and course, lesson and masterclass LCP doesn't regress measurably, even with hundreds of comments.
- **SC-007**: A first page of comments shows within 1 second on 4G for a discussion of 1,000 comments.
- **SC-008**: Instructor emails arrive within 2 minutes of a comment becoming visible, when the mail service is healthy.

## Assumptions

- Courses, masterclasses and lessons are the content this slice covers. Questions arrive in slice 007 using the same mechanisms. No CMS article page type exists yet; About, Goals and Legal pages get no comments or likes.
- A Learner can only post with a verified email, because that is how accounts already sign in.
- Discussions and likes are shared across language versions, like progress in slice 005.
- Likes on comments, notifying authors of replies, @mentions, in-site notification lists, sorting choices, blocking a user from commenting and comment search are out of scope. Deactivating an account in `/admin/` remains the way to stop a persistent abuser.
- Instructors get one email per comment. A digest can come later if volume calls for it.

## Dependencies & Out of Scope

- **Depends on:** slice 001 (accounts, roles, email, audit, export), 003 (courses, instructors), 004 (masterclass), 005 (content keys, one session request per page, route-local client pattern).
- **Out of scope:** a dedicated notifications centre, translation of comments, Q&A (007), share actions (008), and comment analytics (015).
