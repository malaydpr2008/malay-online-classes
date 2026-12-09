# Validation Record: Member profiles (Slice 019)

## Where this slice was built

Owner, 2026-12-09: the code is written on the first PC (allowed by the home-cloud Contract: it "develops code …
and pushes to GitHub only"); **no local build or test run there** (D16). Every check runs on GitHub's CI
(GitHub-hosted runners), which decides, as for every merge.

## Summary: success criteria

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 phone in about a minute | landing → saved < 30 s of steps | `e2e/profile.spec.ts` asserts it on every CI run (first test) | ✅ |
| SC-002 nothing forced | 0 pages ask first (visitor, empty profile; en/hi) | home, course, lesson, article, Answer, `/donate` open as visitor and as an empty-profile member, URL unchanged (`profile.spec.ts`) | ✅ |
| SC-003 sign-up untouched | existing auth tests unmodified and green | `git diff origin/main -- e2e/auth* accounts/tests/test_auth* test_signup* components/auth/forms.tsx` empty; all green | ✅ |
| SC-004 no leaks | 0 responses with another account's phone/email/bio/answers | `profiles/tests/test_privacy.py`: every `/api/v1/` GET as another member and as a visitor, owner's id in every integer slot: 0 | ✅ |
| SC-005 Admin filter + CSV | < 1 min; report < 1 s at 10,000 accounts | filter + CSV in `workspace-profiles.spec.ts`; page of 50 with three filters ≤ 40 queries (test); **timing at 10,000 owed** (`just workspace-load` in the dev VM) | ⏳ |
| SC-006 budgets | home JS ≤ 150 KB, LCP ≤ 2.0 s, CLS ≤ 0.1 | every Lighthouse leg that measured a page passed; `landing` below | ✅ when the last run is green |
| SC-007 en/hi, AA | every new screen | `/me` and `/me/welcome` in `ui-a11y.spec.ts` (en/hi × light/dark): no serious violations | ✅ |

## CI

Run 48358133928 (`5d334c1`, with `main` merged): API 2,378 tests passed · Web 816 unit tests passed, lint, types,
i18n and build · Contract · E2E 775 passed over the three shards (1 flaky, passed on retry) · Lighthouse 15 of 16
(only `landing`, the build-time 404 below). The run on the pull request's last commit decides the merge.

## Budgets

Script size on the article page 161,203 B (`main` 161,204 B): the slice adds no JavaScript file to public pages.
For a visitor it adds the hidden phone banner (~1 KB HTML) and ~25 lines to the inline shell script (which does
nothing until a signed-in session says `ask_phone`).

**Lighthouse flakiness found here and fixed in PR #33** (merged into this branch): `aggregationMethod: median-run`
judged every check on one pass picked by first paint and interactive time; a pass that painted fast but stalled
on a busy runner (blocking time ~1.4 s against ~25 ms in the other two passes) was picked, failing pages whose
other passes scored 1.0 (article 0.74/1.0/1.0; catalog-hi 0.73/0.94/0.99; earlier 018b, 018c, 018d). Now `median`.

**`landing` leg, build-time 404 (CI set-up):** it failed in 4 of 7 full runs, because `/landing-sample` (en) was
prerendered as "not found". The first read of that page encodes its 2400 × 1200 photo as AVIF and WebP at several
widths; during `next build` that can pass the web's 3 s limit (`lib/cms.ts`), and a failed read at build time counts
as a missing page. CI now reads the page once before the build, as it already did for the home page, and prints how
long that took. None was seen on other branches (~60 runs); the slice's two extra prerendered pages (76 → 78) may
have tipped it, not proven. A retry in `softAtBuild` was tried (a77e358), did not help and was removed.

## Load (SC-005)

Owed: `just seed-workspace --volume`, `just seed-profiles --volume 10000`, then time Reports → Learners with three
answer filters (`just workspace-load`) in the dev VM. The filters are indexed `EXISTS` sub-queries
(`profiles_answer_question_user`, GIN on `choices`); the page-of-50 query count is bounded by a test.

## Sign-up untouched (SC-003)

The sign-up form, `finish()` and every auth test are unchanged (diff above). The phone is asked afterwards by the
banner on whatever page sign-up returns to.

## Owner decisions during the build (2026-12-09)

- Older accounts without a phone see the banner too; Later is final.
- The phone prompt is a **banner in the page flow under the header**, not a floating card: CI showed the fixed
  card covering a lesson's "Continue reading" button on a small phone and hiding the staff "Edit this page" pill.

## Owner content edits

- Privacy Policy (`/legal/privacy`, CMS): one sentence that members may add optional profile details (city, state,
  who they are, class, school, subjects, what they want to learn, how they heard of us, a bio) to help us send the
  right information, visible only to them and our Admins.
