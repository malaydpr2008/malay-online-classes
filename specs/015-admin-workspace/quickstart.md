# Quickstart: Admin Workspace & Dashboard (Slice 015)

## See it

```sh
just dev-restart                 # after switching to the branch
just migrate
just seed-cms && just seed-courses && just seed-engagement && just seed-videos && just seed-qa && just seed-donations
just seed-workspace               # new: staff users for every role (dev/CI only) and Learner progress with a known pattern
just dev-up
```

Open `http://127.0.0.1:8080/cms-admin/` and sign in as a seeded staff user (`just seed-workspace` prints each
role's email and TOTP secret; code: `just totp <secret>`).

## Check each story

| Story | Do | Expect |
|---|---|---|
| US1 Dashboard | Open `/cms-admin/` as Admin; switch the period | "Needs your attention" with counts that match each queue; four KPIs with change; the period is remembered |
| US1 Roles | Sign in as the seeded Reviewer | Only comments and suggested questions; no KPIs |
| US2 Branding and menu | Look at the side menu in light and dark mode; open every item | Site logo and colours; groups Content, Courses, Community, Donations, Reports, Settings; every item opens |
| US3 Getting started | On a database with `setup_site` only (the test `test_checklist.py` builds one), open the dashboard | Seven steps, all open; each ticks after doing it |
| US4 Course analytics | Reports → Course analytics → a course | Started, completed, rate, drop-off lesson; funnel per lesson; Download gives the same numbers |
| US5 Learners and audit | Reports → Learners, search part of an email, open one; then Reports → Audit | Read-only facts; the look-up is in the audit list |

## Timing (SC-002)

```sh
just seed-workspace --volume             # dev/CI only: 10,000 Learners, 500,000 progress rows
just workspace-load                      # prints cold and warm times for the dashboard and reports
```

Record the output in `validation.md`.

## Tests

```sh
just verify --fast                       # lint, types, API tests (workspace/tests), web unit tests
just verify                              # + E2E (admin-workspace.spec.ts) on the CI-like stack
```
