# Quickstart: Member profiles (Slice 019)

In the dev VM (`sudo hc-dev exec malay-online-classes -- …`), after `just dev-restart`:

1. `just migrate` — the starting questions appear (Settings → Profile questions).
2. `just seed-profiles` (dev/CI only) — 40 members with varied answers and phones, 5 without a phone; `--volume N`
   adds N generated members for timing.
3. Sign up a new account on any course page (email, Mailpit code): you land back on the course; the card "Add your
   phone number" shows at the bottom; **Add** → `098765 43210` → Save → back on the course; `/me` shows `+919876543210`.
4. Sign up another account, press **Later**: no card on any page; `/me` shows the reminder.
5. `/me` → More about you: pick Student → the class question appears; save; switch to `/hi/me`: all in Hindi.
6. `/cms-admin/` as an Admin → Reports → Learners → filter I am a = Student, Class = Class 10, State = Rajasthan,
   Phone = given → Download CSV. Reports → Audit shows the download.
7. Settings → Profile questions → add "Board" (CBSE / RBSE / Other) with Hindi wording → it shows on `/me`.

Checks: `just verify` (API, web, guards), `just e2e-ci e2e/profile.spec.ts` plus the existing auth specs untouched,
`just workspace-load --volume` (Learners filters < 1 s at 10,000 accounts).
