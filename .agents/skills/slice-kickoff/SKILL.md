---
name: slice-kickoff
description: Start or continue a vertical slice from docs/08-slice-roadmap.md through the Spec Kit flow (specify → clarify → plan → tasks). Use when the user says "start slice 003", "next slice", or "kick off <slice name>".
argument-hint: "<NNN> slice number, e.g. 003"
---

# Slice kickoff

1. Run `bash scripts/slice-brief.sh <NNN>` to get the slice brief. Do not read the whole roadmap.
2. Check the dependencies in the roadmap table: every dependency should be ✅. If one is not, tell the user and stop unless they confirm.
3. Read only the docs the brief touches (use the "Read before touching" table in `GEMINI.md` / `CLAUDE.md`).
4. Invoke `/speckit-specify` with: the brief, plus the relevant rules copied from those docs (field lists, acceptance criteria), plus "Constraints: see constitution I–IX".
5. Run `/speckit-clarify` and resolve open questions with the user.
6. Run `/speckit-plan`. The plan must include the Constitution Check, the en/hi strings, the API endpoints (OpenAPI), the tests that prove each acceptance criterion, and how the slice keeps the performance budgets. Reuse the patterns proven in `specs/000-foundation/` (research decisions, validation.md format).
7. Run `/speckit-tasks`, then `/speckit-analyze`.
8. Set the slice's status in `docs/08-slice-roadmap.md` to 🟨, commit the spec on the slice branch, and summarise for the user (decisions they should check, not the whole plan). **Do not run `/speckit-implement` until the user approves.**
9. After approval, implement story by story with `/speckit-implement`: after each story run `just verify --fast` (and `just verify` when it has E2E), commit (`feat: … (NNN USx)`), and continue to the next story without waiting for "continue". Use `/new-api-resource` and `/new-cms-block` for every new resource or block.
10. When all tasks are done, run `/slice-wrapup`.
