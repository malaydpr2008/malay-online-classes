# Validation Record: Member profiles (Slice 019)

## Where this slice was built

Owner, 2026-12-09: the code is written on the first PC (allowed by the home-cloud Contract: it "develops code …
and pushes to GitHub only"); **no local build or test run there** (D16). Every check runs on GitHub's CI
(GitHub-hosted runners), which decides, as for every merge.

## Summary: success criteria

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 phone in about a minute | landing → saved < 30 s of steps | | ⏳ |
| SC-002 nothing forced | 0 pages ask first (visitor, empty profile; en/hi) | | ⏳ |
| SC-003 sign-up untouched | existing auth tests unmodified and green | | ⏳ |
| SC-004 no leaks | 0 responses with another account's phone/email/bio/answers | | ⏳ |
| SC-005 Admin filter + CSV | < 1 min; report < 1 s at 10,000 accounts | | ⏳ |
| SC-006 budgets | home JS ≤ 150 KB, LCP ≤ 2.0 s, CLS ≤ 0.1 | | ⏳ |
| SC-007 en/hi, AA | every new screen | | ⏳ |

## CI

## Budgets

## Load (SC-005)

## Sign-up untouched (SC-003)

## Owner content edits

- Privacy Policy (`/legal/privacy`, CMS): one sentence that members may add optional profile details (city, state,
  who they are, class, school, subjects, what they want to learn, how they heard of us, a bio) to help us send the
  right information, visible only to them and our Admins.
