---
name: slice-wrapup
description: Finish a vertical slice after implementation — converge (find and build remaining gaps), verify everything (CI, E2E, Lighthouse), write validation.md, mark the roadmap, open the PR, wait for green CI and merge. Use when all tasks of a slice look done, or the user says "wrap up", "finish the slice", "ship it", "converge and merge".
argument-hint: "[NNN] slice number (defaults to the current branch's spec folder)"
---

# Slice wrap-up

Quality gate first, paperwork second, GitHub last. Never skip a step to save time; save tokens by
reading summaries (`just verify`) instead of logs.

1. **Locate:** spec folder = `specs/<branch name>/`. All `tasks.md` items should be `[x]`; if not, finish
   them first (`/speckit-implement`).
2. **Converge:** run `/speckit-converge`. If it appends a Convergence phase, implement those tasks now
   (they are in scope), tick them, and re-run converge only if the fixes were large.
3. **Verify:** `just verify`. On FAIL read the printed excerpt; open `.verify/<step>.log` only if
   the excerpt is not enough. Fix, then re-run (`--fast` while iterating on non-E2E fixes).
   **Lighthouse is gated by CI (Linux), not locally**: Windows builds split JS into extra chunks
   (+~3.5 KB) and score lower, so `--lighthouse` is advisory, for investigating only. Known traps:
   - Home JS budget (153,600 B; CI measures ~153,563 B) is nearly full: shell links to account or
     auth routes need `prefetch={false}`; new shell code must be paid for elsewhere.
   - To read CI's Lighthouse numbers: `gh run download <run> -n lighthouse-en` and look at the lhr JSON.
   - `just e2e-ci` uses project `moc-ci`; never run CI compose without `-p moc-ci`.
4. **Validation record:** write `specs/<slice>/validation.md` in the format of
   `specs/001-accounts-auth/validation.md`: SC table (target, measured, status), test totals,
   constitution re-check I–IX, quickstart results per story, known issues/decisions, CI timing.
   Use numbers from `.verify/*.log` and test names; don't re-run suites just to count.
5. **Docs:** set the slice ✅ in `docs/08-slice-roadmap.md`; update `README.md` Status and the
   `GEMINI.md` and `CLAUDE.md` sections the slice changed (new conventions only; keep `GEMINI.md` under 24 KB); add an ADR if a
   decision affects later slices. Tick the remaining Polish tasks.
6. **Commit** (Conventional Commits, attribution line), **push**, **open the PR** to `main` with
   `gh pr create`: what's in it (per story), quality numbers, known/open items, and an attribution line.
7. **CI:** add the slow jobs once, now: `gh pr edit <n> --add-label full-ci`. Then `gh pr checks <n> --watch --interval 30` (one background command; don't poll). On failure:
   `gh run view <id> --log-failed | grep -E "failure for|found:|Error|FAILED|✘"`, fix, push, repeat.
   **If Actions can't run** (limits or billing, not a failing test): don't stop. Use the backup gate in `GEMINI.md`
   (`just verify`, `just lcp-compare`, record it in `validation.md`), then merge and report the CI run still owed.
8. **Merge** when green, or when the backup gate passes: `gh pr merge <n> --merge` (merge commit keeps per-story history), then
   `git checkout main && git pull --ff-only`. GitHub decisions are delegated: don't ask.
9. **Report** to the user in a few lines: merged PR, SC status, anything pending on their side
   (keys, manual checks), and the next slice from the roadmap. Suggest starting it in a **new
   session** with `/slice-kickoff <next>`.
