# Implementation Plan: Engagement (Slice 006)

**Branch**: `006-engagement` | **Date**: 2026-11-05 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/006-engagement/spec.md`

## Summary

Learners like courses and lessons, and everyone reads their discussions. Learners comment, reply, edit and report; moderators work a queue in the CMS admin, which also catches listed words; instructors are emailed about new comments and can pin, mark answers and hide on their own courses.

A new `engagement` app holds likes, comments and reports. All rules, including the like threshold, are enforced by the server. Public pages stay ISR: counts on cards are server-rendered, and the discussion loads in the browser as its section nears the viewport, through a lazily imported route-local bundle.

## Technical Context

**Language/Version**: Python 3.13, TypeScript strict

**Primary Dependencies**: Django 5.2, DRF, drf-spectacular, Celery, Wagtail 8.1, django-auditlog; Next.js 16, next-intl. **No new dependencies.**

**Storage**: PostgreSQL (hub DB `malay_online_classes_db`): three new tables, three new `SiteSettings`/`CoursePage` columns. Redis: throttles and the 60 s threshold cache.

**Testing**: pytest, Vitest, Playwright + axe, Lighthouse CI

**Target Platform**: Docker on the Windows dev PC; home Ubuntu server (i7-4770K, 32 GB) later

**Project Type**: Web application (`apps/api`, `apps/web`, `packages/api-client`)

**Performance Goals**: first comment page within 1 s on 4G at 1,000 comments (SC-007); a bounded query count per list

**Constraints**: home JS ≤ 153,600 B; LCP ≤ 2.0 s; CLS ≤ 0.1; no client components in blocks or the shell; public pages stay ISR

**Scale/Scope**: 4 user stories, 31 functional requirements, 1 new app, about 14 endpoints, 1 admin queue, 1 email template, no new blocks

## Constitution Check

*Gate: passed before Phase 0, re-checked after Phase 1 design.*

| Principle | How this slice complies | Status |
|---|---|---|
| I. API-first | Every learner and instructor capability is an endpoint ([contract](contracts/engagement-api.md)). The threshold, edit window and permissions are decided by the server; `like_threshold` leaves the public API. No shell script changes | ✅ |
| II. Vertical slices | Spec Kit flow; branch and spec folder match; demoable with `just seed-engagement` | ✅ |
| III. Test-first | Thresholds, permissions, states and matching are tested with the code; every story has API and E2E tests (table below) | ✅ |
| IV. Bilingual, structured | All strings en + hi (table below), bilingual email. Comments are plain text, not raw HTML | ✅ |
| V. Premium, accessible, fast | Tokens only; axe on all new UI; budgets below | ✅ |
| VI. Secure, private | Roles per [permissions](contracts/permissions.md); staff actions need 2FA and are audit-logged without comment text; shortened names, no public photos; export and purge covered; no markup or links in comments | ✅ |
| VII. Self-hosted | No new services or containers; one new Celery task on the existing queue | ✅ |
| VIII. Simplicity | Counts are derived, no counter columns; the word list is one text field; no notifications centre | ✅ |
| IX. Automate | `/new-api-resource`; `just seed-engagement`; `lcp-compare` gains course and lesson pages | ✅ |

Post-design re-check: no new violations.

## Project Structure

### Documentation

```text
specs/006-engagement/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md
├── contracts/engagement-api.md · contracts/permissions.md
├── checklists/requirements.md
└── validation.md          (at wrap-up)
```

### Source Code

```text
apps/api/
├── engagement/                # NEW
│   ├── models.py              # Like, Comment, CommentForReview (proxy), Report
│   ├── targets.py             # (kind, key) → public page; the registry for slice 007
│   ├── likes.py · names.py · profanity.py     # pure-ish rules
│   ├── services.py            # create, edit, delete, report, pin, answer, hide, approve, restore
│   ├── selectors.py           # discussion reads, keyset paging, queue
│   ├── permissions.py · throttles.py · serializers.py · views.py · urls.py
│   ├── signals.py · tasks.py · wagtail_hooks.py · privacy.py
│   ├── data/starter_words.txt
│   ├── templates/engagement/email/new_comment_{subject,message}.txt
│   ├── management/commands/seed_engagement.py
│   └── tests/
├── cms/{models,api,serializers}.py + migration   # threshold fix, new settings
├── courses/{models,api,serializers}.py + migration  # allow_comments, like_count on cards
├── accounts/privacy.py        # export section, format_version 3
└── config/settings/{base,ci}.py · config/urls.py  # app, throttles, routes

apps/web/src/
├── components/engagement/     # NEW, route-local only:
│   ├── labels.ts · server-labels.ts
│   ├── LikeButton.tsx · DiscussionLoader.tsx (lazy import boundary)
│   └── Discussion · CommentItem · CommentForm · ReportDialog · ModeratorMenu
├── components/courses/LikeCount.tsx + CourseCard.tsx   # plain markup, no state
├── lib/engagement/api.ts      # generated-client wrapper over @/lib/api
└── app/[locale]/{courses/[course],courses/[course]/[lesson],masterclass/[course]}/page.tsx

apps/web/e2e/engagement-*.spec.ts · scripts/lcp-compare.sh · justfile · docs/{02,03,04,08}, CLAUDE.md
```

**Structure Decision**: a separate `engagement` app, because comments are public, moderated content with their own rules, reused by slice 007.

## Performance budgets

| Budget | How it holds |
|---|---|
| Home and catalog JS | No shell or block client code. `LikeCount` is markup with no state, safe in both server and client cards (`MyLearning` renders `CourseCard` in a client component). An ESLint rule blocks engagement imports from `blocks/` and `components/shell/`. CI (or the backup gate) decides |
| Course, lesson, masterclass JS | Only `LikeButton` and `DiscussionLoader` load at first; `Discussion` arrives by `import()` when near the viewport (R2). Sizes recorded in `validation.md` |
| CLS ≤ 0.1 | Like button has a fixed size with a reserved count slot. The discussion is below the fold with a min-height placeholder. The lesson's Comments tab appears server-rendered |
| LCP ≤ 2.0 s | LCP remains server-rendered text and images. No engagement request starts before the page is interactive; the summary is requested when idle |
| Server | Indexed reads, keyset paging, bounded queries (asserted), 60 s threshold cache. Pages stay cached, so card counts add one query per render, not per view |

## en/hi strings

Namespace `engagement`. `just i18n-check` enforces both. Hindi is a first draft, to be reviewed with `/ui-review`.

| Key | English | Hindi |
|---|---|---|
| `like` / `liked` | Like / Liked | पसंद करें / पसंद किया |
| `likeCount` | {count} likes | {count} लोगों ने पसंद किया |
| `comments` / `commentsTab` | Comments ({count}) / Comments | टिप्पणियाँ ({count}) / टिप्पणियाँ |
| `commentsEmpty` | No comments yet. Be the first to share a thought. | अभी कोई टिप्पणी नहीं। अपनी बात सबसे पहले लिखें। |
| `commentsClosed` | Comments are closed. | टिप्पणियाँ बंद हैं। |
| `signInToComment` | Sign in to join the discussion | चर्चा में शामिल होने के लिए साइन इन करें |
| `placeholder` / `reply` / `post` | Add a comment… / Reply / Post | टिप्पणी लिखें… / जवाब दें / भेजें |
| `nameNotice` | Others will see your name as {name}. | दूसरों को आपका नाम {name} दिखेगा। |
| `learner` | Learner | शिक्षार्थी |
| `edit` / `delete` / `save` / `cancel` | Edit / Delete / Save / Cancel | बदलें / हटाएँ / सहेजें / रद्द करें |
| `edited` | edited | संपादित |
| `confirmDelete` | Delete this comment? | यह टिप्पणी हटाएँ? |
| `deletedPlaceholder` | Comment deleted | टिप्पणी हटा दी गई |
| `removedPlaceholder` | Comment removed | टिप्पणी हटाई गई |
| `awaitingReview` | Awaiting review. Only you can see this for now. | समीक्षा बाकी है। अभी यह सिर्फ़ आपको दिख रही है। |
| `removedNotice` | Removed by a moderator. Only you can see this. | मॉडरेटर ने इसे हटा दिया। यह सिर्फ़ आपको दिख रही है। |
| `report` / `reported` | Report / Reported | रिपोर्ट करें / रिपोर्ट की गई |
| `reportThanks` | Thanks. A moderator will take a look. | धन्यवाद। मॉडरेटर इसे देखेंगे। |
| `reasonSpam` / `reasonAbuse` | Spam / Abuse or harassment | स्पैम / अपशब्द या उत्पीड़न |
| `reasonInappropriate` / `reasonOther` | Inappropriate for learners / Something else | शिक्षार्थियों के लिए अनुचित / कुछ और |
| `reportNote` | Anything to add? (optional) | कुछ और बताना चाहें? (वैकल्पिक) |
| `instructorBadge` | Instructor | प्रशिक्षक |
| `instructorAnswer` | Instructor answer | प्रशिक्षक का उत्तर |
| `pinned` | Pinned | पिन की गई |
| `pin` / `unpin` | Pin / Unpin | पिन करें / पिन हटाएँ |
| `markAnswer` / `unmarkAnswer` | Mark as answer / Remove answer label | उत्तर चिह्नित करें / उत्तर का निशान हटाएँ |
| `hide` | Hide | छिपाएँ |
| `verify2fa` | Confirm your two-step code to do this. | यह करने के लिए अपना टू-स्टेप कोड पुष्टि करें। |
| `loadMore` / `viewReplies` | Load more / View {count} more replies | और दिखाएँ / {count} और जवाब देखें |
| `tooFast` | You're posting quickly. Please wait a moment and try again. | आप बहुत जल्दी भेज रहे हैं। थोड़ा रुककर फिर कोशिश करें। |
| `loadFailed` / `retry` | Couldn't load comments. / Try again | टिप्पणियाँ लोड नहीं हो सकीं। / फिर कोशिश करें |
| `postFailed` | Couldn't post. Your text is still here. | भेजा नहीं जा सका। आपका लिखा यहीं है। |
| `parentGone` | This comment is no longer available. | यह टिप्पणी अब उपलब्ध नहीं है। |
| `charsLeft` | {count} characters left | {count} अक्षर बाकी |

Email (`new_comment`): subject "New comment on {title}" / "{title} पर नई टिप्पणी"; body with the excerpt, the author's public name and the link. The lesson's server-rendered tab uses `commentsTab`, with no number, because counts aren't in cached HTML. Relative dates use `Intl.RelativeTimeFormat`.

## Tests that prove each acceptance criterion

| Criterion | Tests |
|---|---|
| **Roadmap: hidden at 24, shown at 25** / US1 / SC-001 | `engagement/tests/test_likes.py`: 24 → `null`, 25 → number, on summary, like response, cards and details; threshold change; idempotence; language versions share a like. `e2e/engagement-likes.spec.ts`: both seeded courses, Visitor round trip |
| **Roadmap: visible to anonymous** / US2 / SC-002 | `tests/test_comments_read.py`: anonymous list, order, paging, placeholders, field allow-list. `e2e/engagement-comments.spec.ts`: Visitor reads on all three page types, en and hi; post, reply, edit, delete; 429 keeps text; closed comments |
| Edit window, two levels, duplicates | `tests/test_comments_write.py`: 14:59 and 15:01, reply to a reply, 60 s duplicate, parent gone, length, control characters |
| **Roadmap: reported appears in queue** / US3 / SC-003 | `tests/test_reports.py`: once per user, not own, stays public, count rises. `tests/test_queue.py`: queue membership, approve, hide, restore, conflict, bulk, Content Editor refused, 2FA. `e2e/engagement-moderation.spec.ts`: report → Reviewer sees it → approve |
| Profanity / SC-005 | `tests/test_profanity.py`: the flagged and harmless sets, including Devanagari, romanised Hindi, and tricks. `tests/test_comments_write.py`: hold and recheck on edit |
| Pre-moderation | `tests/test_comments_write.py`: off by default; on holds < 24 h, not ≥ 24 h |
| US4 / SC-008 | `tests/test_instructor.py`: badge follows assignment, own course only, 2FA gate, one pin. `tests/test_notify.py`: one email, language, not to self, none when held, sent on approval, no resend on edit, broker failure doesn't fail the post. `e2e/engagement-instructor.spec.ts` |
| FR-011, public name | `tests/test_names.py`: Latin and Devanagari, one word, empty, instructor; `test_comments_read.py` asserts no full name, email or avatar |
| FR-019, audit | `tests/test_permissions.py`, `tests/test_audit.py` (no comment text in the log) |
| FR-026 | `tests/test_privacy.py`: export section; grace period hides and cancel restores; purge removes text and keeps others' replies |
| Content lifecycle | `tests/test_targets.py`: unpublished 404 and data kept, deleted page removes rows, masterclass lesson refused |
| SC-006, SC-007 | CI Lighthouse and JS budget, or `just lcp-compare` on the backup gate; query counts asserted in `test_comments_read.py`; timing at 1,000 comments in `validation.md` |
| FR-029 | axe in the new E2E specs: both themes and languages; keyboard-only post and report |
| Slice's own rule | Vitest: `Discussion` isn't imported statically by any route; ESLint rule |

## Complexity Tracking

No constitution exceptions in this slice: no shell script changes and no client-side rule mirrors.

## CI cost

No new workflows or matrix legs. Two to three new E2E spec files add a little to the `full-ci` run, which is used once for this slice when Actions works. While Actions is blocked, the backup gate applies (constitution 1.2.0).
