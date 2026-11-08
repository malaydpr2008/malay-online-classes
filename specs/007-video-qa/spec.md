# Feature Specification: Video Q&A (Slice 007)

**Feature Branch**: `007-video-qa`

**Created**: 2026-11-08

**Status**: Draft

**Input**: User description: "Slice 007 · Video Q&A. Scope: Question model and admin, answers list and detail pages, user suggestion form and queue, comments and likes on questions, block 8. Acceptance: the admin publishes a question with a video answer, and a user's suggestion flows through the queue. Constraints: see constitution I–IX." (see `docs/08-slice-roadmap.md` § 007, `docs/02-course-structure.md` §§ 6, 7, 9, `docs/03-domain-model.md`, `docs/04-roles-permissions.md`, `docs/05-information-architecture.md`, `docs/06-cms-blocks.md` block 8)

## Clarifications

### Session 2026-11-08

- Q: How much search does `/answers` get in this slice? → A: Word search over title and question text in English and Hindi. Meaning-based search, typo tolerance and similar-question hints stay in slice 010.
- Q: How is the asker credited on a published answer? → A: Only if the Learner ticks an unticked "Show my name if this is answered" box on the form; the credit is "Priya S.". Unticking it later in "My questions" removes it.
- Q: Is the Learner emailed when their suggestion changes status? → A: Only when it is answered, with a link to the Question, in their language. Declines show only under "My questions".
- Q: Can a Question be published without a video? → A: No. Publishing needs a video that is ready to play; the written answer is optional.

## User Scenarios & Testing *(mandatory)*

Actors:
- **Visitor:** anyone not signed in. Reads answers, comments and public like counts.
- **Learner:** any signed-in user. Suggests questions, follows their own suggestions, likes and comments on answers.
- **Editor:** a Content Editor. Creates and edits answered questions and works the suggestion queue; can't publish when the review workflow is on.
- **Publisher:** a Reviewer, Admin or Super Admin. Publishes questions and moderates their comments.

"Question" means a published question with its answer, shown at `/answers/{question}`. "Suggestion" means a question a Learner sends in, which may later become a Question.

### User Story 1 - The admin publishes a question with a video answer (Priority: P1)

An Editor creates a Question in the admin: a title, the question in a few sentences, a video from the video library as the answer, an optional written answer, a subject, tags and an optional link to a related course or lesson. They add the Hindi version, and a Publisher publishes it. It appears at `/answers/{question}` in both languages, where a Visitor watches the answer.

**Why this priority**: it holds the first half of the acceptance criterion, and every other story needs published Questions.

**Independent Test**: create a Question with a library video in the admin, publish it, and open its page as a Visitor in English and Hindi. Confirm the video plays, the related course link works, and the page is in the site's cached public pages.

**Acceptance Scenarios**:

1. **Given** an Editor with a library video, **When** they create a Question with title, question text, video, subject and tags and a Publisher publishes it, **Then** its page shows the question, plays the video answer, and shows the written answer when there is one.
2. **Given** a published Question linked to a course or lesson, **When** a Visitor opens it, **Then** a card leads to that course or lesson; an unpublished target shows no card.
3. **Given** a Question without a Hindi version, **When** the Hindi page is requested, **Then** the site follows its existing rule for untranslated content.
4. **Given** an Editor, **When** they try to publish with the review workflow on, **Then** it goes to review, as for courses; a Learner or Instructor role has no access to Questions in the admin.
5. **Given** a Question whose video is still processing or has failed, **When** a Publisher tries to publish, **Then** publishing is refused with a clear reason.
6. **Given** a published Question is edited and republished, **When** a Visitor next loads it or the list, **Then** they see the change without a deployment.
7. **Given** a Question is unpublished, **When** anyone opens its address, **Then** they get "not found", and it leaves the list, block 8 and search.

---

### User Story 2 - A visitor browses and finds answers (Priority: P1)

A Visitor opens `/answers` and sees answered questions newest first, each as a card with title, subject, a video thumbnail and duration. They narrow by subject or tag, switch to "Most liked", or type words to search. On a question's page, related questions invite them to keep watching.

**Why this priority**: the list is how people reach answers; without it Questions are only reachable by direct link.

**Independent Test**: publish 30 Questions across subjects, then filter, sort, search in English and Hindi and page through results as a Visitor on a mid-range phone.

**Acceptance Scenarios**:

1. **Given** published Questions, **When** a Visitor opens `/answers`, **Then** they see the newest first, 12 per page, with "Load more" or pages that keep a shareable address.
2. **Given** subject and tag chips, **When** the Visitor picks one, **Then** only matching Questions show, and the address reflects the filter.
3. **Given** "Most liked", **When** chosen, **Then** Questions order by like count, ties by newest; counts below the like threshold are used for ordering but never shown.
4. **Given** a search for words in the title or question text, in English or Hindi, **When** submitted, **Then** matching Questions show, best matches first; no match shows a friendly empty state with a "Suggest this question" link.
5. **Given** a Question's page, **When** it loads, **Then** up to 4 related Questions show (most shared tags first, then same subject, then newest), never including itself.
6. **Given** the site navigation, **When** a Visitor looks for Q&A, **Then** `/answers` is reachable as described in `docs/05-information-architecture.md`.

---

### User Story 3 - A learner suggests a question and it flows through the queue (Priority: P1)

A Learner can't find their answer and presses "Ask a question". They write a short title and details, pick a subject if they know it, and send it. The admin queue shows it as New. An Editor accepts it, records a video, publishes a Question from it, and the suggestion becomes Answered with a link to that Question. Another suggestion is a duplicate, so the Editor declines it and points to the existing answer. The Learner sees each status under "My questions" in their account.

**Why this priority**: it holds the second half of the acceptance criterion.

**Independent Test**: as a Learner, submit a suggestion. As an Editor, accept it, create and publish a Question from it, and mark it answered. Confirm the Learner sees "Answered" with the link. Decline a second suggestion with a reason and an existing-answer link, and confirm the Learner sees both.

**Acceptance Scenarios**:

1. **Given** a signed-in Learner, **When** they submit a title (10–150 characters) and details (up to 1,500 characters), **Then** they see confirmation and the suggestion appears under "My questions" as New.
2. **Given** a Visitor, **When** they press "Ask a question", **Then** they go to sign-in and return to the form, with nothing lost that they had typed in this tab.
3. **Given** a New suggestion, **When** an Editor opens the queue, **Then** they see it oldest first with title, details, subject, language, age and the Learner's public name, and can filter by status.
4. **Given** a suggestion, **When** an Editor accepts it, **Then** it becomes Accepted; **when** they decline it, **Then** they must choose a reason (duplicate, out of scope, unclear, other), may add a note to the Learner, and may link an existing Question.
5. **Given** an Accepted suggestion, **When** an Editor creates a Question from it, **Then** the title, details and subject are copied in as a starting point, and once that Question is published the suggestion becomes Answered and links to it.
6. **Given** a status change, **When** the Learner opens "My questions", **Then** they see the new status, the note if any, and the linked Question when it is published. When it becomes Answered they are also emailed once, in their language, with the link; a decline sends no email.
7. **Given** a Learner, **When** they submit more than 3 suggestions in a day, **Then** the next is refused with a clear message, keeping their text.
8. **Given** a suggestion containing a word on the site's profanity list, **When** it is submitted, **Then** it is accepted for the Learner, and marked in the queue with the matched words.
9. **Given** a Learner, **When** they withdraw their own New suggestion, **Then** it leaves the queue; Accepted or later ones can't be withdrawn.
10. **Given** a Question credited to the Learner who asked it, **When** it is published, **Then** the page shows "Asked by Priya S." only if the Learner ticked "Show my name if this is answered" (unticked by default); otherwise no name shows.
11. **Given** each queue action, **When** it completes, **Then** who did what and when is in the audit log; Visitors, Learners and Instructors can't see the queue.

---

### User Story 4 - Learners like and discuss answers (Priority: P2)

Under a Question, Learners like it and discuss it in the same way as on lessons: the same like threshold, comments with replies, reports and the moderation queue.

**Why this priority**: it reuses slice 006 and adds value, but answers work without it.

**Independent Test**: like a Question 25 times and confirm the count shows, post a comment and reply, report it, and confirm it appears in the existing moderation queue labelled as a Question.

**Acceptance Scenarios**:

1. **Given** a Question with 24 likes, **When** viewed, **Then** no count shows; at 25 it shows on the page and its card (the card may lag by up to 1 hour).
2. **Given** a Question, **When** a Learner comments, replies, edits, deletes or reports, **Then** every rule from slice 006 applies unchanged.
3. **Given** a reported or flagged comment on a Question, **When** a Moderator opens the queue, **Then** it is listed with a link to the Question.
4. **Given** a Question's "allow comments" setting is off, **When** anyone opens it, **Then** existing comments are readable and the form says comments are closed.
5. **Given** a Question's Hindi and English pages, **When** either is opened, **Then** they share one discussion and like state.
6. **Given** a new public comment on a Question, **When** it is posted, **Then** no instructor email is sent; Questions have no instructor.

---

### User Story 5 - The home page shows Q&A highlights (Priority: P2)

An Editor adds block 8, "Q&A highlights", to the home page or another CMS page. In "latest" mode it shows the newest 3–6 Questions; in "manual" mode the Editor picks them. Each card links to the Question.

**Why this priority**: it drives traffic to answers but isn't needed for the acceptance criterion.

**Independent Test**: add the block in both modes to a page, publish, and confirm it renders in both languages and that the home page keeps its performance budgets.

**Acceptance Scenarios**:

1. **Given** block 8 in "latest" mode with 4 items, **When** the page renders, **Then** it shows the 4 newest published Questions in the page language.
2. **Given** "manual" mode, **When** an Editor picks 3–6 Questions, **Then** they show in the chosen order; an unpublished pick is skipped and fewer cards show.
3. **Given** no published Questions, **When** the block renders, **Then** it shows nothing rather than an empty frame.
4. **Given** a Question is published or unpublished, **When** the page is next served, **Then** "latest" mode reflects it within the site's normal refresh time.
5. **Given** the block on the home page, **When** measured, **Then** home first-load JS stays under 150 KB and LCP under 2.0 s.

---

### Edge Cases

- **Video removed or failing later:** a published Question whose library video is deleted can't happen (videos in use can't be deleted); if playback fails, the page shows the written answer and the player's existing error state.
- **YouTube video:** a library video that is a YouTube link plays in YouTube's player, as lessons do.
- **Duplicate submission:** identical title from the same Learner within 10 minutes returns the existing suggestion instead of creating another.
- **Suggestion of a deleted Question:** if a Question linked to an Answered suggestion is unpublished or deleted, the Learner sees "Answered" without a link.
- **Learner account deletion:** their suggestions are deleted at purge; a Question credited to them drops the credit. Suggestions are in the Learner's data export.
- **Language:** the suggestion records the language the Learner used; Editors answer in either or both.
- **Slug change:** renaming a Question's address redirects the old one, as for courses.
- **Many Questions:** the list stays fast at 2,000 published Questions; filters and search are done by the server.
- **Empty states:** no Questions yet, no results for a filter, and no suggestions yet each have a friendly message in both languages.

## Requirements *(mandatory)*

### Functional Requirements

**Questions**

- **FR-001**: Editors MUST be able to create Questions with: title, question text (plain, up to 1,500 characters), video answer from the video library, optional written answer built from the shared lesson block set, subject, tags, optional related course or lesson, optional asker credit, and publish date.
- **FR-002**: Questions MUST be translatable into Hindi through the same translation workflow as other CMS content, and have stable bilingual addresses `/{locale}/answers/{question}`.
- **FR-003**: Access MUST follow `docs/04-roles-permissions.md`: Super Admin and Admin CRUDP, Editor CRU, Reviewer RUP, under the staff 2FA policy; other roles have none.
- **FR-004**: Publishing MUST require a video that is ready to play; the written answer is optional.
- **FR-005**: Publishing, editing and unpublishing MUST refresh the Question page, the list and block 8 without a deployment, using the existing revalidation approach.

**Browsing**

- **FR-006**: `/answers` MUST list published Questions newest first, 12 at a time, with subject and tag filters and "Most liked" ordering, all reflected in the address.
- **FR-007**: The list MUST offer word search over title and question text in English and Hindi. Meaning-based search, typo tolerance and related-by-meaning are slice 010.
- **FR-008**: Question pages MUST show up to 4 related Questions chosen by subject and tags.
- **FR-009**: Public pages MUST remain cached and meet the performance budgets; the player and discussion load only on the Question page.

**Suggestions**

- **FR-010**: Signed-in Learners MUST be able to submit suggestions (title 10–150 characters, details up to 1,500, optional subject, credit opt-in), at most 3 per day, with the duplicate rule in Edge Cases.
- **FR-011**: Suggestions MUST move New → Accepted → Answered, or New/Accepted → Declined (with a reason and optional note and link). Withdrawn is allowed from New, by the Learner.
- **FR-012**: The admin MUST provide a suggestion queue, filterable by status and oldest first, showing the open count in the menu, with actions accept, decline, and "create Question from this". Editors, Reviewers, Admins and Super Admins use it.
- **FR-013**: A suggestion MUST become Answered automatically when its linked Question is first published.
- **FR-014**: Learners MUST see their own suggestions and statuses in "My questions" in their account. Nobody else sees another Learner's suggestions outside the admin.
- **FR-015**: Suggestion text MUST be checked against the site's profanity list and marked in the queue; it is never shown publicly as written, so it isn't held.
- **FR-016**: Asker credit MUST be opt-in on the suggestion form (unticked by default), changeable by the Learner in "My questions", and show only the public name format of slice 006 ("Priya S.").
- **FR-017**: The Learner MUST be emailed once, in their language and in the background, when their suggestion becomes Answered; no email is sent for other status changes.

**Engagement and blocks**

- **FR-018**: Questions MUST support likes and comments with every slice 006 rule, shared across language versions, with an "allow comments" setting (default on) and moderation in the existing queue.
- **FR-019**: Block 8 "Q&A highlights" MUST offer "latest" and "manual" sources with 3–6 items, the shared block options, and render on the server with no added client JavaScript.

**Privacy and platform**

- **FR-020**: Suggestions MUST be in the Learner's data export and deleted at account purge; credit is removed.
- **FR-021**: Every Learner and Visitor capability MUST be in the documented API for the mobile app; the queue is an admin screen.
- **FR-022**: All new interface text and emails MUST exist in English and Hindi.
- **FR-023**: New pages and forms MUST meet WCAG 2.2 AA.
- **FR-024**: Every queue action and Question publish MUST be audit-logged.

### Key Entities

- **Question**: title, question text, video answer, written answer, subject, tags, related course or lesson, asker credit, publish date, allow comments; one per language version, sharing likes and discussion.
- **Question suggestion**: Learner, title, details, subject, language, credit opt-in, status, decline reason and note, linked Question, matched words, timestamps.
- **Q&A highlights block**: source (latest or manual), item count, chosen Questions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An Editor can create and send for publishing a Question with an existing library video in under 5 minutes.
- **SC-002**: A suggestion goes from submission to Answered, with the Learner seeing the link, entirely through the admin and site with no developer help.
- **SC-003**: The `/answers` list and a Question page meet LCP ≤ 2.0 s and CLS ≤ 0.1 on mid-range mobile over 4G; home stays under 150 KB first-load JS with block 8 on it.
- **SC-004**: Filtering or searching 2,000 Questions returns results in under 1 second on 4G.
- **SC-005**: A Learner can submit a suggestion in under 1 minute from pressing "Ask a question".
- **SC-006**: Every slice 006 like and comment acceptance test passes against a Question.

## Assumptions

- Questions are written by staff. Learners never publish content directly; suggestions are private.
- Questions have no instructor, so no instructor emails or badges apply to their discussions.
- Similar questions while typing, typo-tolerant search and meaning-based related questions are slice 010 (its roadmap scope names them). This slice leaves a place for them in the form and page.
- Share sheet, OG images and FAQ/VideoObject structured data for Questions are slice 008.
- One video answer per Question.
- A suggestion's subject is a hint; the Editor sets the Question's subject.

## Dependencies & Out of Scope

- **Depends on:** slice 001 (accounts, roles, audit, export), 002 (CMS, blocks, revalidation), 003 (subjects, tags, courses), 004 (video library and player), 006 (likes, comments, moderation, profanity list).
- **Out of scope:** semantic search and similar-question hints (010), sharing and SEO (008), YouTube playlist sync (007a), answering suggestions by text only by email, and public voting on suggestions.
