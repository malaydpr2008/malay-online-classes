# Validation Record: Easier to use (Slice 026a)

Built from a walk through the screens (the owner had not named hard screens yet), web only, one branch (PR #54). Every
check runs on GitHub's CI.

| Criterion | Measured by | Status |
|---|---|---|
| US1 Vidya Setu one tap from any page; one institute opens straight away | `e2e/setu.spec.ts`: picture menu → Vidya Setu → the institute's home; the back link shows the list | ⏳ full run |
| US1 a head reaches attendance in at most 3 taps | the same walk: picture, Vidya Setu, Mark attendance (its address checked) | ⏳ full run |
| US2 no sideways scroll at 360 px | every `accessible()` call in `setu.spec.ts` (about 30 pages, en and hi) | ⏳ full run |
| US2 buttons follow the roles | Overview shows only what the institute's roles allow; the API still refuses the rest | ✅ by reading |
| US3 16 px buttons, home budget kept | Lighthouse and the JS budget in the full run (CSS only, one small link in the shell) | ⏳ full run |
| US3 intros ≤ 120 letters in both languages | `tests/unit/short-intros.test.ts` | ⏳ CI |
| US3 the Hindi read aloud on a phone | the owner | ⏳ owner |

## Not done here
- **The owner's own list** (delivery D) and the staff area: a small step 026b when the owner names screens.
- A `glob` security notice (Dependabot #37, medium, a build-time tool): fixed with the next dependency upkeep, which
  rebuilds the lock file on the server.
