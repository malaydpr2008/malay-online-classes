# Quickstart: Validating Learner Progress (Slice 005)

## Setup

```bash
just dev-restart      # after switching to the slice branch
just migrate
just seed-cms && just seed-courses && just seed-videos
```

Use two separate browser profiles (A and B) and one Learner account. Open `http://127.0.0.1`, not `localhost`.

## Scenarios

| # | Do | Expect | Proves |
|---|---|---|---|
| 1 | Profile A: sign in, play a video lesson about 1 min, close the tab. Profile B: sign in, open the same lesson | "Resuming from mm:ss", within 15 s of where A stopped; "Start over" works | SC-001, US1 |
| 2 | Repeat 1 with a YouTube lesson, and with an article | Same; article offers "Continue reading" | SC-001 |
| 3 | Open the lesson with `?t=30` | Starts at 0:30, not the saved position | US1.3 |
| 4 | Seek to 89%, then 90% | Not complete, then complete; tick and course progress update | SC-003 |
| 5 | Press undo, then watch past 90% again | Returns to not complete, then completes again | US2.3 |
| 6 | Finish a video that has a next lesson. Repeat and cancel | 5 s countdown, then next lesson; Cancel stops it; keyboard works | US2.7 |
| 7 | Switch the completed lesson to Hindi | Still complete | US2.6 |
| 8 | Private window: watch part of one lesson, complete another. Open home and catalog | Resume and ticks on lesson pages; **no** row or rings on home or catalog | US3.1, clarification 2 |
| 9 | Sign up in that window. Check `moc-progress` in dev tools, then profile B | Key gone; progress on B | SC-002 |
| 10 | Repeat 8–9 with sign-in by a seeded account with its own progress on the same lessons | Completion wins, highest percent kept | US3.3 |
| 11 | Block the merge request in dev tools, sign in, unblock, reload | Merge completes on reload, nothing doubled | US3.4 |
| 12 | Open `/me/learning`, home, catalog as a Learner with progress | Sections, row (max 6) and rings correct; new Learner sees empty states and no row | US4 |
| 13 | Save a course and a lesson; check on B; unsave one. As a Visitor, press Save and sign in | Saved on both; Visitor returns to the page with it saved | US5 |
| 14 | Unpublish a course with progress and reload My Learning; republish | Left out, then back with data intact | US4.7 |
| 15 | Catalog: sort by Most watched after `just shell` → run `learning.refresh_course_counts` | Started courses rank first; no count visible | FR-024a |
| 16 | Request a data export; run the purge test | `learning` section present; nothing left after purge | SC-008 |

## Automated

```bash
just verify --fast      # while iterating
just verify             # lint, types, API + unit tests, i18n, client diff, E2E
just e2e -- progress    # the slice's E2E specs
```

Lighthouse and the home JS budget are decided by CI on Linux (SC-004).

## Measured once (record in `validation.md`)

- `python scripts/progress-load.py --viewers 200 --minutes 5` against the production image: error rate, report p95, and home, catalog and lesson latency compared with idle (SC-006). Home-server timing belongs to slice 014.
- CLS for a signed-in Learner with the row, first visit and returning visit (SC-004).
- Requests per playback minute in the network panel (SC-005).
