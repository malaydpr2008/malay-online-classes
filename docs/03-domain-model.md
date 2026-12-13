# 03 · Domain Model

Django apps and their main entities. `*` means localized (en/hi via wagtail-localize or
translated fields).

## Learning & content
```mermaid
erDiagram
  SUBJECT ||--o{ COURSE : groups
  COURSE ||--o{ CHAPTER : has
  CHAPTER ||--o{ LESSON : has
  LESSON }o--o| VIDEO_ASSET : plays
  COURSE }o--o{ TAG : tagged
  COURSE }o--o{ INSTRUCTOR : taught_by
  LEARNING_PATH ||--o{ PATH_ITEM : orders
  PATH_ITEM }o--|| COURSE : references
  USER ||--o{ LESSON_PROGRESS : tracks
  LESSON ||--o{ LESSON_PROGRESS : tracked_in
  USER ||--o{ BOOKMARK : saves
  QUESTION }o--o| VIDEO_ASSET : answered_by
  QUESTION }o--o| COURSE : relates_to
  USER ||--o{ QUESTION_SUGGESTION : asks
  USER ||--o{ COMMENT : writes
  USER ||--o{ LIKE : gives
  COMMENT }o--o| COMMENT : replies_to
```
- `COMMENT`, `LIKE`, `BOOKMARK` and `REPORT` target any content through
  `(content_type, object_id)`.
- `EMBEDDING(content_type, object_id, lang, vector(384), updated_at)` is a single table for semantic search.
  As built in slice 010 (`apps/api/search/`, `specs/010-search-recommendations/data-model.md`): `SearchEmbedding` is
  addressed by `(kind, key, locale)` (the content's `translation_key`, like engagement targets), next to
  `SearchDocument` (weighted word index) and `SearchTerm` (typo lexicon). All three are derived and rebuildable.

Built in slice 003 (`apps/api/courses/`, `specs/003-course-catalog/data-model.md`): `CoursesIndexPage`,
`CoursePage`, `ChapterPage`, `LessonPage` (pages); `Subject`, `Tag`, `Instructor`, `LearningPath` + `PathItem`
(translatable snippets); orderables `CourseTag`, `CourseInstructor`, `CourseResource`, `RelatedCourse`,
`LessonResource`. Tags are snippets, not django-taggit (they must be translatable). Redirects use Wagtail's
`Redirect` model (ADR-0008).

Built in slice 004 (`apps/api/videos/`, `specs/004-video-pipeline/data-model.md`): `VideoAsset` snippet (one
video, reused by lessons, trailers and Video embed blocks; private original, HLS stream under an unguessable
path), `LessonPage.video` / `markers`, orderables `LessonCaption`, `LessonTranscript`, and `CoursePage.trailer`.

Built in slice 007a (`apps/api/ytsync/`, `specs/007a-youtube-playlist-sync/data-model.md`): `PlaylistLink` (a
YouTube playlist → one series course with a landing chapter, or one chapter), `SyncedItem` (playlist entry → video
and English lesson; state present / left / kept / deleted_on_site), `SyncRun` (units used) and `SyncProblem` (one
open problem per kind, emailed once). `VideoAsset.youtube_available` and `LessonPage.about_video` were added.

Built in slice 007 (`apps/api/qa/`, `specs/007-video-qa/data-model.md`): `AnswersIndexPage` and `QuestionPage`
(pages; video, subject and related course or lesson synchronised across languages), orderable `QuestionTag`, and
`QuestionSuggestion` (status new, accepted, answered, declined or withdrawn; `credit_consent`). Engagement gained the
`question` kind with no change to existing rows.

Built in slice 006 (`apps/api/engagement/`, `specs/006-engagement/data-model.md`): `Like`, `Comment` (state visible, held,
hidden or deleted; proxy `CommentForReview` for the admin queue), `Report`; `CoursePage.allow_comments`; `SiteSettings`
gains `premoderate_new_accounts` and `blocked_words`, and `like_threshold` now means what docs/02 says (default 25).

## CMS
Built in slice 002 (`apps/api/cms/`, `specs/002-cms-core-home/data-model.md`): `HomePage`, `StandardPage`,
`LegalPage` (version + last updated), snippets `Testimonial`, `NavigationMenu`, `Footer`,
`Announcement` (all translatable), and generic `SiteSettings`. Paths follow the English tree; Hindi
pages mirror them. `CoursesIndexPage` and `AnswersIndexPage` arrive with slices 003/007.

`HomePage`, `StandardPage` (About, Goals, Donate…), `LegalPage`, `CoursesIndexPage`,
`AnswersIndexPage` are Wagtail pages with a `body` StreamField of blocks (see
`06-cms-blocks.md`).

**Saved blocks (slice 018a, `specs/018a-layout-tools/data-model.md`):** snippet `SavedBlock` (translatable, draft/live,
revisions, locking, workflow "Review before publishing", preview): `name` (translatable), `purpose` (synchronised),
`content` (exactly one block from the page set minus Hero, Announcement, Continue learning and placements). Pages,
articles and Section columns hold placements (`saved_block`: the English snippet's id); the API resolves each to the
live version in the reader's language, else English, else nothing. Wagtail's reference index lists the usage.

**Blog (slice 018, `apps/api/blog/`; `docs/05-information-architecture.md` § Blog, ADR-0016):** `BlogIndexPage` (one per language,
optional intro `body`) → `ArticlePage` (title, slug, dek, cover image, `body` with the article block set, category,
tags, ordered authors, featured flag, optional social image; `reading_minutes` derived on save, never edited). An
article may exist in one language only (created directly under that language's blog). Snippets: `BlogCategory`
(translatable) and `Author` (name, photo, translatable bio, optional link to a user and to an `Instructor`). Tags
reuse the course `Tag` snippet (one tag can gather courses and articles). `published_at` is set on first publish
and copied to translations; the article's engagement target is its first-created public version. Snippets: `Testimonial*`, `Announcement*`, `NavigationMenu*`,
`FooterSettings*`, `SiteSettings` (social links, UPI VPA, like threshold, comment moderation, contact info).

**Hindi copies of snippets (slice 018b, built; owner, 2026-12-06):** a Hindi page can choose only Hindi versions of
translatable snippets, so an author or category created in the admin (English only) left Hindi articles with an
empty list. Creating an `Author`, `BlogCategory`, `Tag`, `Subject`, `Instructor`, `LearningPath` or `Testimonial`
in the admin in one language now creates its missing other-language copy at once (`core.translations`, Wagtail's
`after_create_snippet` hook, `copy_for_translation`, text copied as it is, audit-logged), so it is choosable
everywhere straight away; editors translate the name, bio and description when they like. `manage.py
ensure_translations` (also run by `setup_site`, so every deploy) creates the missing copies of existing snippets;
seeds write their Hindi text into the copy only while it still equals the English. Synchronised fields keep
working as now; a copy is never overwritten once made.

## Accounts
```mermaid
erDiagram
  USER ||--|| PROFILE : has
  USER }o--o{ GROUP : member_of
  USER ||--o{ SOCIAL_ACCOUNT : links
  USER ||--o| STUDENT : may_be
  USER ||--o| INSTRUCTOR : may_be
  USER ||--o{ CONSENT_RECORD : gives
```
`User` has a custom model from day one: email as the login, plus name, phone, preferred language
and avatar. `ConsentRecord` stores purpose, version, timestamp and IP (DPDP).

**Profiles (built, slice 019):** the phone is asked once a person has signed up (D6, D7; never required); the
account gains `bio`, `phone_prompt_later_at` and `details_note_dismissed_at`. Profile details are data in the app
`profiles`: `ProfileQuestion` (Admin-edited, archived not deleted) with `ProfileChoice` (stable keys), and
`ProfileAnswer` (one per member and question; text or choice keys; deleted with the account).

**Telegram link (built, slice 020):** `User.verified_phone` + `phone_verified_at` (verified only while it equals
`phone`). App `telegram`: `TelegramAccount` (1:1 with `User`), `LinkCode` (hash, 15 min, one use), `HandledUpdate` (id
and outcome, 7 days, never content), `TelegramSettings` (one row). `ConsentRecord` gains `action` (given / withdrawn)
and `text_version` for the purpose `telegram_updates`.

**Telegram workspace I (built, slice 021):** `Chat` (audience, join mode, one link) → `Topic`, `Membership` and
`JoinRequest` (connected members only); `Post` (with `PostPhoto`, `PostButton`) → `Delivery` (one per chat and topic, sent
once).

**Telegram workspace II (built, slice 022):** `Event` → `EventAnswer` (one per person; a visitor only as a code) and the
`Post`s it makes (`event`, `part`). A `Post` with `to=members` → `MemberDelivery` (one per member, sent once, kept 90
days). `SavedText` starts a post. Details: `docs/10-profile-and-telegram.md` §6.

**Automatic Telegram posts (built, slice 023):** `AutoRule` (one per kind of page) → `Post` with `source` and
`source_key`; `Noticed` (kind + `translation_key`, once) remembers every page that was new.

**Vidya Setu, now Shreeji Tutorials' institute service (built, slice 024; app `setu`, which keeps its name, ADR-0020):** `Institute` (status waiting → approved ⇄ paused, or declined → sent again)
→ `Person` (one per account and institute, with one or more of four roles; an institute always keeps a head), `Invite`
(hash of a link, 7 days, one use), `Record` (append-only, for its heads) and `Paper` (90 days). `StepCode`: the head's code
by Telegram. Nothing in other apps points at an institute. Details: `docs/11-vidya-setu.md`.
Slice 025: `Course` → `Batch` (teacher = a `Person`), `FormChoices`, `Registration` (new → in contact → accepted, waiting or
declined) → `Student` (number per year from `Series`; `StudentPaper`, `StudentLog`) ← `StudentAccess` (account as self or
parent; made by a registration or a `JoinCode`), `PublicPage` (draft, live) with `PagePicture`. Parents are contacts inside
the student's answers, not rows. Every reference between these tables is a pair with the institute (ADR-0019).
Slice 026: `DocumentSettings` (one per institute: who signs, the receipt note, the kinds in use) and `IssuedDocument`
(receipt, admission letter, "studies here" letter, identity card: a number per kind and financial year from `Series`, a
10-character check code, what was printed frozen in `values`; never changed, only cancelled; at most one live card per
student). `ClassDay` (a batch on a date) → `Mark` (one per student, present or not) and `ClassDayLog` (append-only:
who saved and what changed). No sums over documents anywhere (V5).

Badges and ranking scores are reserved for later.

## Institute
**Built in slice 016 (app `institute`):**
- `InstitutePage` (Wagtail page, `BasePage`): the Shreeji Tutorials page at `/institute`, one per home, slug fixed to
  `institute` (owner of that reserved slug). Created by `seed_cms` / `setup_site` as an English **draft**; every link
  to it (menu, footer, hero, band) uses the page chooser, so it hides itself until an Editor publishes the page.
- `PartnerInstitute` (translatable snippet, one per language, admin Settings → "Partner institute", Admin only):
  name, address and WhatsApp message are translated; WhatsApp number, phone, `opens_at`, `closes_at` and
  `open_days` (ISO weekdays) are synchronised from English. The API derives the `wa.me` link (`institute.api`) and
  sends `SiteChrome.institute`. Saving it revalidates the website. Apart from the site's own contact (`SiteSettings`).

The institute domain below is slices 011–013.

```mermaid
erDiagram
  PROGRAM ||--o{ FEE_PLAN : priced_by
  PROGRAM ||--o{ BATCH : runs
  BATCH }o--|| TEACHER : led_by
  ENQUIRY }o--o| PROGRAM : interested_in
  ENQUIRY ||--o{ FOLLOW_UP : has
  ENQUIRY |o--o| STUDENT : converts_to
  STUDENT ||--o{ GUARDIAN : has
  STUDENT ||--o{ ENROLLMENT : has
  ENROLLMENT }o--|| BATCH : in
  ENROLLMENT }o--|| FEE_PLAN : uses
  ENROLLMENT ||--o{ FEE_INSTALLMENT : schedules
  ENROLLMENT ||--o{ FEE_ADJUSTMENT : discounts
  STUDENT ||--o{ PAYMENT : pays
  PAYMENT ||--o{ PAYMENT_ALLOCATION : allocates
  PAYMENT_ALLOCATION }o--|| FEE_INSTALLMENT : settles
  PAYMENT ||--|| RECEIPT : produces
  BATCH ||--o{ CLASS_SESSION : schedules
  CLASS_SESSION ||--o{ ATTENDANCE : records
  BATCH ||--o{ EXAM : holds
  EXAM ||--o{ RESULT : grades
  STUDENT ||--o{ STUDENT_DOCUMENT : uploads
```
See `07-institute.md` for statuses and rules.

## Donations
`DonationIntent(amount?, name?, message?, show_on_wall, created_at, utm)` is optional and
self-reported, because UPI has no callback without a gateway. The admin can mark one as verified.

Built in slice 009 (`apps/api/donations/`, `specs/009-donations-goals-about/data-model.md`): `DonationIntent` stores
`amount_paise`, name, message, `show_on_wall`, UTM source/medium/campaign, `flagged`, `verified_at/by` and
`wall_approved_at/by`, and deliberately nothing about the person (no account, email, phone or IP; no `created_by`).
`DonatePage` is the one "Our goals & donate" page (slug `donate`, its own web route). `SiteSettings` gains
`upi_payee_name`, `upi_note` and `upi_prefill_amounts`; changes to the UPI fields are audit-logged.

## Cross-cutting
- `AuditLog`: Wagtail's log for content, plus `django-auditlog` for institute and accounts.
- `Notification(user, kind, payload, read_at)`, `EmailLog`.
- `ShareEvent(kind, key, channel, language, campaign, created_at)`: anonymous and append-only (no user,
  IP or URL; slice 008), `RedirectRule`.
- Every model has `created_at`, `updated_at`, `created_by`. Soft delete (`is_archived`) for
  institute records. Money is stored in **paise** (integer), never as a float.

Built in slice 005 (`apps/api/learning/`, `specs/005-learner-progress/data-model.md`): `LessonProgress` (FK to the
English source lesson; the course comes from the tree path) and `Bookmark` (generic; courses and lessons are exposed
for now). `CoursePage.learners_started` orders the Most watched sort and is never served.
