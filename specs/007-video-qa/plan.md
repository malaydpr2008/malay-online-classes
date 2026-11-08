# Implementation Plan: Video Q&A (Slice 007)

**Branch**: `007-video-qa` | **Date**: 2026-11-08 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/007-video-qa/spec.md`

## Summary

Staff publish answered questions with a video answer at `/answers/{question}`, in English and Hindi. Visitors browse, filter, sort and word-search them. Learners suggest questions; staff work a queue in the CMS admin, and publishing a Question from a suggestion marks it answered and emails the Learner. Questions get the 006 likes and discussion, and block 8 shows highlights on CMS pages.

A new `qa` app holds `AnswersIndexPage`, `QuestionPage` (Wagtail pages, R2) and `QuestionSuggestion`. Engagement gains a `question` kind (R11). Public pages stay ISR; only the Question page loads the player and discussion, and block 8 is a server component.

## Technical Context

**Language/Version**: Python 3.13, TypeScript strict

**Primary Dependencies**: Django 5.2, DRF, drf-spectacular, Wagtail 8.1, wagtail-localize, Celery, django-auditlog; Next.js 16, next-intl. **No new dependencies.**

**Storage**: PostgreSQL (hub DB): page tables for `AnswersIndexPage`, `QuestionPage`, `QuestionTag`; table `QuestionSuggestion`. Search uses PostgreSQL FTS (`simple`) without a new index (R4). Redis: throttles.

**Testing**: pytest, Vitest, Playwright + axe, Lighthouse CI

**Target Platform**: Docker on the Windows dev PC; home Ubuntu server later

**Project Type**: Web application (`apps/api`, `apps/web`, `packages/api-client`)

**Performance Goals**: list and search over 2,000 Questions < 1 s on 4G (SC-004); bounded query counts on list and detail

**Constraints**: home JS ≤ 153,600 B; LCP ≤ 2.0 s; CLS ≤ 0.1; no client components in blocks or the shell; public pages ISR

**Scale/Scope**: 5 user stories, 24 functional requirements, 1 new app, 2 page types, 1 model, 6 endpoints (+ 006 routes with a new kind), 1 admin queue, 1 email, 1 block, 4 web routes

## Constitution Check

*Gate: passed before Phase 0, re-checked after Phase 1 design.*

| Principle | How this slice complies | Status |
|---|---|---|
| I. API-first | Every Visitor and Learner capability is an endpoint ([contract](contracts/qa-api.md)); the video rule, states, limits, credit and like threshold are decided by the server. No shell script changes | ✅ |
| II. Vertical slices | Spec Kit flow; branch = spec folder; demoable with `just seed-qa` | ✅ |
| III. Test-first | States, permissions, credit, publish gate, search and limits tested with the code; every story has API and E2E tests (below) | ✅ |
| IV. Bilingual, structured | Questions translate through wagtail-localize; the written answer uses the lesson block set; all strings en + hi; bilingual email | ✅ |
| V. Premium, accessible, fast | Tokens and existing components; axe on new pages; budgets below | ✅ |
| VI. Secure, private | Roles per [permissions](contracts/permissions.md); 2FA on the admin; audit without suggestion text; credit only with consent and in "Priya S." form; export and purge covered | ✅ |
| VII. Self-hosted | No new services; one Celery task on the existing queue | ✅ |
| VIII. Simplicity | Pages instead of custom workflow; FTS without new index; reuse of 006 engagement, 004 player, 003 block pattern | ✅ |
| IX. Automate | `/new-api-resource qa QuestionSuggestion`, `/new-cms-block QaHighlights`; `just seed-qa`; `lcp-compare` gains two pages | ✅ |

Post-design re-check: no new violations.

## Project Structure

### Documentation

```text
specs/007-video-qa/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md
├── contracts/qa-api.md · contracts/permissions.md
├── checklists/requirements.md
└── validation.md          (at wrap-up)
```

### Source Code

```text
apps/api/
├── qa/                        # NEW
│   ├── models.py              # AnswersIndexPage, QuestionPage(+Form), QuestionTag, QuestionSuggestion
│   ├── public.py              # public_questions(): live, locale, playable video
│   ├── selectors.py           # list, filters, facets, search (R4), related (R5), my suggestions
│   ├── services.py            # submit, withdraw, credit, accept, decline, reopen, mark_answered
│   ├── serializers.py · views.py · urls.py · throttles.py · permissions.py
│   ├── signals.py             # page_published → mark_answered; revalidate
│   ├── tasks.py               # notify_answered (R9)
│   ├── wagtail_hooks.py · admin_views.py   # Suggested questions queue (R7)
│   ├── privacy.py             # export section
│   ├── site_setup.py          # index pages, group page permissions
│   ├── templates/qa/email/answered_{subject,message}.txt
│   ├── management/commands/seed_qa.py
│   └── tests/
├── cms/blocks/qa_highlights.py + registration   # block 8
├── cms/models.py              # HomePage.subpage_types
├── engagement/{targets,services,tasks}.py       # question kind; no course → no instructor
├── accounts/privacy.py        # format_version 4
└── config/settings/base.py · config/urls.py     # app, throttle rate, routes

apps/web/src/
├── app/[locale]/answers/page.tsx                 # list (ISR; dynamic when q present)
├── app/[locale]/answers/[question]/page.tsx      # detail (ISR)
├── app/[locale]/answers/ask/page.tsx             # suggestion form (client, noindex)
├── app/[locale]/me/questions/page.tsx            # My questions (client, noindex)
├── components/qa/             # QuestionCard, QuestionFilters, SearchBox, RelatedQuestions, AskedBy,
│                              # client/SuggestionForm, client/MySuggestions, labels
├── blocks/QaHighlightsBlock.tsx + registry.ts    # server component
├── lib/qa/api.ts              # generated-client wrapper
├── config/upcoming-routes.ts  # /answers removed
└── messages/{en,hi}.json      # namespace qa

apps/web/e2e/qa-*.spec.ts · scripts/lcp-compare.sh · lighthouserc · justfile · docs/{02,03,04,05,06,08}, CLAUDE.md
```

**Structure Decision**: a separate `qa` app (R1); engagement is extended through its registry rather than copied.

## Performance budgets

| Budget | How it holds |
|---|---|
| Home JS ≤ 150 KB | Block 8 is a server component with links and images only; the existing ESLint rule keeps client code out of `blocks/`. CI (or the backup gate) decides |
| `/answers` LCP ≤ 2.0 s, CLS ≤ 0.1 | ISR server render; cards use fixed 16:9 thumbnails with sizes (first row `priority`); filters are links, the search box is a plain GET form, so no client JS is needed for browsing |
| Question page | Server-rendered title and question are the LCP; the player stays a facade until pressed (004); `LikeButton` and `DiscussionLoader` load as on lessons. Sizes recorded in `validation.md` |
| Search | One ranked query over ≤ 2,000 rows (R4) plus facets; query count asserted; timing at 2,000 recorded |
| Ask / My questions | Route-local client bundles, not imported elsewhere (Vitest guard as in 006) |

## en/hi strings

Namespace `qa`. `just i18n-check` enforces both. Hindi is a first draft, reviewed with `/ui-review`.

| Key | English | Hindi |
|---|---|---|
| `title` | Answers | उत्तर |
| `intro` | Short video answers to learners' questions. | शिक्षार्थियों के सवालों के छोटे वीडियो उत्तर। |
| `searchLabel` / `searchPlaceholder` | Search answers / Search questions… | उत्तर खोजें / सवाल खोजें… |
| `allSubjects` | All subjects | सभी विषय |
| `sortNewest` / `sortLiked` | Newest / Most liked | नवीनतम / सबसे ज़्यादा पसंद किए गए |
| `results` | {count, plural, one {# answer} other {# answers}} | {count} उत्तर |
| `loadMore` | Load more | और दिखाएँ |
| `emptyList` | No answers yet. Check back soon. | अभी कोई उत्तर नहीं। जल्द ही फिर देखें। |
| `emptyResults` | No answers match. Can't find yours? | कोई उत्तर नहीं मिला। आपका सवाल नहीं मिला? |
| `ask` | Ask a question | सवाल पूछें |
| `published` | Answered {date} | {date} को उत्तर दिया गया |
| `askedBy` | Asked by {name} | {name} ने पूछा |
| `writtenAnswer` | Written answer | लिखित उत्तर |
| `relatedContent` | Learn more in | इसमें और जानें |
| `related` | Related questions | संबंधित सवाल |
| `formTitle` / `formIntro` | Ask a question / We answer the most useful questions with a short video. | सवाल पूछें / सबसे उपयोगी सवालों का उत्तर हम छोटे वीडियो में देते हैं। |
| `fieldTitle` / `fieldDetails` / `fieldSubject` | Your question / More details (optional) / Subject (optional) | आपका सवाल / और जानकारी (वैकल्पिक) / विषय (वैकल्पिक) |
| `creditConsent` | Show my name ({name}) if this is answered | उत्तर मिलने पर मेरा नाम ({name}) दिखाएँ |
| `submit` / `submitted` | Send / Thanks! You can follow it in My questions. | भेजें / धन्यवाद! आप इसे "मेरे सवाल" में देख सकते हैं। |
| `signInToAsk` | Sign in to ask a question | सवाल पूछने के लिए साइन इन करें |
| `dailyLimit` | You can send 3 questions a day. Please try again tomorrow. | आप एक दिन में 3 सवाल भेज सकते हैं। कृपया कल फिर कोशिश करें। |
| `charsLeft` | {count} characters left | {count} अक्षर बाकी |
| `myQuestions` | My questions | मेरे सवाल |
| `statusNew` / `statusAccepted` / `statusAnswered` / `statusDeclined` / `statusWithdrawn` | Sent / Planned / Answered / Not answered / Withdrawn | भेजा गया / योजना में / उत्तर दिया गया / उत्तर नहीं दिया गया / वापस लिया गया |
| `reasonDuplicate` / `reasonOutOfScope` / `reasonUnclear` / `reasonOther` | Already answered / Outside what we teach / Not clear enough / Other | पहले से उत्तर दिया गया / हमारे विषयों से बाहर / पर्याप्त स्पष्ट नहीं / अन्य |
| `seeAnswer` | Watch the answer | उत्तर देखें |
| `withdraw` / `confirmWithdraw` | Withdraw / Withdraw this question? | वापस लें / यह सवाल वापस लें? |
| `noSuggestions` | You haven't asked anything yet. | आपने अभी तक कुछ नहीं पूछा है। |
| `submitFailed` | Couldn't send. Your text is still here. | भेजा नहीं जा सका। आपका लिखा यहीं है। |
| `blockSeeAll` | All answers | सभी उत्तर |

Email (`answered`): subject "Your question has an answer: {title}" / "आपके सवाल का उत्तर आ गया: {title}"; body with the title and the link in the Learner's language. Admin screens are English, as the rest of the CMS admin.

## API endpoints

See [contracts/qa-api.md](contracts/qa-api.md): `GET /questions/`, `GET /questions/{slug}/`, `GET|POST /me/question-suggestions/`, `PATCH /me/question-suggestions/{id}/`, `POST /me/question-suggestions/{id}/withdraw/`; the 006 engagement routes with `kind=question`; block 8 in the page API. The client is regenerated with no diff in CI.

## Tests that prove each acceptance criterion

| Criterion | Tests |
|---|---|
| **Roadmap: admin publishes a question with a video answer** / US1 | `qa/tests/test_publish.py`: publish with a ready video; refused while processing, failed, or missing; Editor goes to review with the workflow on; Learner/Instructor no admin access; unpublish → 404 and gone from list and block; edit triggers revalidation. `e2e/qa-publish.spec.ts`: seeded Question plays in en and hi; related course card |
| **Roadmap: a suggestion flows through the queue** / US3 | `qa/tests/test_suggestions.py`: submit, lengths, duplicate in 10 min, 3/day throttle, withdraw only from new, ownership 404, profanity flagged not held. `qa/tests/test_queue.py`: accept, decline needs reason, reopen, concurrent decision, permissions (Editor yes, Learner no), 2FA, audit without text. `qa/tests/test_answered.py`: first publish marks answered once, email once in the Learner's language, broker failure doesn't fail publishing, unpublished answer hides the link. `e2e/qa-suggestion.spec.ts`: Learner submits → Editor accepts and creates → Reviewer publishes → Learner sees Answered and link |
| Credit (Q2) | `qa/tests/test_credit.py`: none without consent; "Priya S." with consent; untick and account deletion remove it |
| US2 browse / SC-004 | `qa/tests/test_list.py`: order, paging, subject and tag filters, facets, liked sort hides counts below threshold, English and Devanagari search, ranking, empty results, related (≤ 4, not self), bounded queries, timing at 2,000. `e2e/qa-browse.spec.ts`: filter, sort, search, load more, shareable URL, axe |
| US4 engagement / SC-006 | `engagement/tests/test_targets.py`: `question` kind resolves, unpublished 404, rows on the English source. `engagement/tests/test_notify.py`: no instructor email for questions. Parametrise the existing like-threshold and comment tests over `question`. `e2e/qa-engagement.spec.ts`: like, comment, report appears in queue |
| US5 block 8 | `cms/tests/test_blocks.py`: latest and manual, 3–6, unpublished skipped, language, empty cards. Vitest render test; `/dev/blocks` fixture; home budget in CI |
| FR-020 export/purge | `qa/tests/test_privacy.py`: export section, format 4; purge removes suggestions and credit |
| FR-022 strings | `just i18n-check`; email templates in both languages tested |
| FR-023 a11y | axe in each new E2E spec, both themes and languages; keyboard-only submission |
| SC-003 budgets | CI Lighthouse on `/answers` and a Question page, home JS budget; or `just lcp-compare` on the backup gate |

## Complexity Tracking

No constitution exceptions: no shell script changes and no client-side rule mirrors.

## CI cost

No new workflows. Five new E2E spec files run in the single `full-ci` run for this slice on the `dev-pc` runner. If it can't run, the backup gate applies (constitution 1.2.0).
