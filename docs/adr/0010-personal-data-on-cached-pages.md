# ADR-0010: Personal data on cached pages

**Status:** Accepted (slice 005, 2026-11-05)

## Context

Public pages are ISR and identical for everyone, and the home page has a hard JavaScript budget: 152,639 B of 153,600 B before this slice. Next.js bundles every client component of the CMS route into its entry chunk, even through `dynamic()`. Slice 005 must still show personal data on those pages: progress rings on course cards, a "Continue learning" row, and the merge of a Visitor's on-device progress at sign-in, which has to work for every sign-in method.

## Decision

1. **Home, catalog and every page with course cards:** personal work runs in the existing inline shell script (`components/shell/enhance-script.ts`), which ships as HTML outside the JS budget. Blocks and the shell may not import `components/progress` or `lib/progress` (ESLint).
2. **Course, lesson, masterclass, path and My Learning pages:** route-local client components in `components/progress/`, which never reach the home bundle.
3. **One session request per page load:** after the page's `load` event (3 s at most; earlier, it delayed the LCP image by about 570 ms), the shell script asks `/api/v1/me/session/`. It exposes the promise as `window.mocSession`. `AccountMenu` and route-local components read it. Sign-in and sign-out reload the page, so one answer per load stays correct.
4. **The merge runs before that promise resolves,** on any page. A page load is the one point every sign-in method passes through, and a failure retries on the next page. Everything else that reads progress therefore sees merged data.
5. **Two exceptions to constitution principle I** (version 1.1.0): the shell script uses plain `fetch` and can't import the generated client (a test checks its paths against `schema.yml`), and a Visitor's device mirrors the completion and resume rules for display, using thresholds from the API. The server re-decides everything at the merge.

## Consequences

- Visitors pay for one request per page, as before, and nothing more. Their pages get no extra client code, and CLS stays 0.
- The shell script grows. It is in every page's HTML, so additions must stay small and its size is recorded in each slice's `validation.md`.
- Personal UI in the shell script is plain DOM code, without React or the generated types. Anything more elaborate belongs on a route-local page.
- A returning Learner's row reserves its space through a `moc-continue` hint set by the previous visit. A Learner's very first row can shift the page once.

## Alternatives rejected

- **A client `ContinueLearning` component:** breaks the home JS budget.
- **Server-rendering personal data:** ends ISR for public pages.
- **A non-HttpOnly "signed-in" cookie:** one more thing to keep true across session expiry.
- **A server-side merge on sign-in (allauth signal):** the server can't see `localStorage`.
