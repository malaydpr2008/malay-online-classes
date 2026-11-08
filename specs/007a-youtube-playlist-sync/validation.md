# Validation Record: YouTube Playlist Sync (Slice 007a)

## Summary: success criteria (2026-11-08)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| Roadmap: a title edited on YouTube updates on the site after the next sync / SC-001 | Live English lesson and curriculum show it within 10 s of the sync | `test_sync_updates.py`: a published lesson gets the new title and About text through a normal publish (page history "Updated by YouTube sync", slug unchanged); with an editor draft open, the live row and a new draft revision both change and the draft's other edits stay unpublished; the website is revalidated (coalesced by `cms.revalidate`, 2 s). Seen on the dev stack: `just yt-sync --fixtures-variant v2` → `/courses/physics-on-youtube/…` shows the new title | ✅ |
| Roadmap: a new playlist video appears as a draft / SC-002 | Draft, never public until published | `test_sync_create.py` (order, durations, poster from the best thumbnail, landing-chapter fallbacks, adoption of a hand-made lesson, upcoming live skipped), `test_link.py`; E2E `ytsync-lesson.spec.ts`: a draft synced lesson is 404 | ✅ |
| Roadmap: a daily sync stays well inside the free quota / SC-003 | ≤ 100 units for 10 × 200 videos (≤ 1 % of 10,000) | **90 units** (`test_quota.py::test_daily_volume_10_playlists_of_200`); a 200-video playlist costs 9, a 600-video one 25. Site ceiling 2,000/day on the Pacific day | ✅ |
| SC-004 unavailable video gone within one sync, one alert | One sync, exactly one email | `test_availability.py` (deleted/private, processing, not embeddable, blocked in India; comes back by itself), `test_problems.py` (one email to the linker in their language, none on later syncs or on recovery, Admins as fallback) | ✅ |
| SC-005 no-op sync of 200 videos | 0 revisions, 0 revalidations, < 30 s | 0 revisions, 0 audit entries, 0 revalidations; **1.0 s** for 200 unchanged videos, 9 units (`test_order.py`) | ✅ |
| SC-006 Editor links a playlist in under 2 minutes | One form | The admin form takes a link and a course or chapter; the first sync starts at once. Not timed with a person | ✅ by design, not timed |
| SC-007 public budgets unchanged | Home JS, LCP, CLS as before | No client code added; "About this video" is a server component below the player (§ Performance) | ✅ (§ Performance) |

**Test totals:** API **1,179** pytest (1,029 before this slice: 146 in `ytsync`, 4 for the lesson API field). Web **355** Vitest (5 new). E2E on the production image (`just e2e-ci`, `--workers=2`): **309 passed, 73 skipped, 0 failed**. Lint, types, i18n, migrations, build and client drift are clean (`just verify` ci step: PASS).

## Check-first items (roadmap)

| Item | Result |
|---|---|
| Can an API key read unlisted videos? | Not stated by Google's docs; designed for public and unlisted with a plain refusal on 403/404. **Live check owed** with the owner's key: `just yt-check <unlisted playlist>` (research C1) |
| API key setup without a card | Steps in `docs/09-ops.md`; secondary sources agree no billing is needed. **Confirm when the key is created** (C2) |
| Hindi titles and YouTube's translations | `videos.list part=localizations` returns `localizations.hi`; the sync uses it once to create a Hindi draft (clarification Q2). Whether a key may read `localizations` is part of the live check; without it the sync notes it once and continues (C3) |

## Constitution re-check (after implementation)

| Principle | Result |
|---|---|
| I. API-first | The only public change, `lesson.about_video`, is in OpenAPI and the generated client. Hiding rules live in `courses.public` and `VideoAsset.is_playable`; the web re-implements nothing. Admin features are Wagtail admin views, like 004's Videos admin |
| II. Vertical slices | Spec → clarify (4 questions) → plan → tasks → analyze → implement (6 stories, a commit each) → converge (1 task) |
| III. Test-first | Client, parsing, unavailability, ordering, live/draft writes, states, alerts, quota, Hindi and permissions each tested; every acceptance criterion maps to tests |
| IV. Bilingual, structured | The sync never writes Hindi except one first Hindi draft from YouTube's own translation; "About this video" and both emails in en + hi (`just i18n-check`) |
| V. Premium, accessible, fast | Tokens only; axe (WCAG A/AA, serious) clean on the synced lesson in both themes; screenshots at 360 px (en light, hi dark) and 1280 px |
| VI. Secure and private | Key only in env, never rendered (test); read-only API; recorded responses refused by prod settings (test); descriptions are text with `rel="nofollow ugc noopener noreferrer"` links (no markup, test); posters fetched only from YouTube's image hosts; admin under the staff 2FA policy; every sync write in page or video history |
| VII. Self-hosted | No new service: one beat entry at 03:30 IST and tasks on the default worker; ~1 s and 9 units per 200-video playlist |
| VIII. Simplicity | `requests` (already installed) for three GETs; a field and a subquery instead of a new pipeline status; Hindi prefill by `copy_for_translation` instead of segment bookkeeping |
| IX. Automate | `just seed-ytsync`, `just yt-sync`, `just yt-check`; recorded-response variants reused by tests, seeds and E2E |

## Quickstart results

| Scenario | Result |
|---|---|
| 1 New video arrives as a draft | Dev stack: `v2` → "1 new", draft in playlist position; automated (`test_sync_create.py`) |
| 2 Title edited on YouTube | Dev stack: `v2` → new title on the live lesson; automated (`test_sync_updates.py`) |
| 3 Daily sync inside the quota | 3 units per sync of the demo playlist; 90 units for 10 × 200 (test) |
| 4 Unavailable | Automated (`test_availability.py`, `test_problems.py`) |
| 5 Left the playlist / Keep | Automated (`test_availability.py`, `test_admin.py`) |
| 6 Hindi prefill | Automated (`test_hindi.py`) |
| 7 Errors (no key, bad key) | Automated (`test_admin.py`, `test_quota.py`, `test_problems.py`) |
| 8 Live check with a real key | **Owed** (needs the owner's key) |

## Known issues and decisions

- **Live YouTube check owed** (clarification Q4): everything is built and tested against recorded responses. Unlisted playlists and `localizations` must be confirmed with a real key before relying on them.
- **Unavailable means hidden**, not greyed out: a lesson whose video is unavailable or left the playlist disappears from the course and comes back by itself (spec assumption). Published state is kept.
- **YouTube's Hindi** fills only a first Hindi draft, which an editor publishes. A channel that adds Hindi later on YouTube gets it only for lessons the site hasn't translated yet.
- **Translations aren't flagged out of date automatically** by wagtail-localize, for sync edits or manual ones; editors use "Sync translated pages" (research R11).
- **Order rule as built:** synced lessons take the slots synced lessons hold, in playlist order; other lessons keep their exact positions (research R7).
- **Seeded catalog counts:** `seed_ytsync` adds a public series course in Mathematics, so `courses-catalog.spec.ts` counts went up by one.
- **Flaky test seen once:** `engagement-instructor.spec.ts` timed out on staff 2FA setup in one run and passed in the next (no change).
- **Process note:** two overlapping `just verify` runs shared the reused test database and reported false failures; verify runs alone from now on.

## Performance

`just lcp-compare main` on the Windows dev PC (production builds, real throttling, median of 3; advisory locally,
CI on Linux decides). Scripts are **byte-for-byte unchanged** on every page; LCP differences are run-to-run noise.

| Page | main LCP | this tree LCP | Scripts (both) |
|---|---|---|---|
| `/` | 1,090 ms | 1,102 ms | 155,982 B |
| `/hi` | 1,574 ms | 1,336 ms | 155,982 B |
| `/courses` | 1,243 ms | 1,237 ms | 155,982 B |
| `/hi/courses` | 1,470 ms | 1,348 ms | 155,982 B |
| `/courses/algebra-basics` | 1,110 ms | 975 ms | 161,655 B |
| `/courses/algebra-basics/what-is-a-variable` (lesson route) | 1,013 ms | 1,023 ms | 180,161 B |
| `/answers` | 1,082 ms | 943 ms | 155,982 B |
| `/answers/demo-q01` | 1,089 ms | 1,070 ms | 169,838 B |

The synced lesson itself isn't in the comparison (it doesn't exist on `main`); it uses the same lesson route and adds
only server markup below the player.

## CI

PR #29, run [42494295829](https://github.com/malaydpr2008/malay-online-classes/actions/runs/42494295829) on
`3545112` (`full-ci` label, self-hosted `dev-pc` runner): **all green**. The earlier run 42494284543 on the same
commit was cancelled by the labelled run (concurrency group), not failed.

| Job | Result | Time |
|---|---|---|
| API · lint, types, migrations, tests, schema | pass | 16m02s |
| Web · lint, format, types, unit tests, i18n, build | pass | 1m38s |
| Contract · generated client is up to date | pass | 1m20s |
| E2E · Playwright 1/2 · 2/2 | pass | 15m33s · 7m43s |
| Lighthouse · en, hi, catalog-en, catalog-hi, course-landing, video-lesson, masterclass, answers, question | pass (simulated gate + real-throttling LCP gate) | 4m11s–4m53s each |

Wall time ≈ 1 h 23 min (jobs run one at a time on the single runner).
