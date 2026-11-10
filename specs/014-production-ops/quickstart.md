# Quickstart: validate slice 014

## Part A: in this repo (first PC and CI)

1. **Unit and API tests:** `just verify --fast`. This covers the guards, `setup_site`, `restore_check`,
   `migration_state`, the seed guards, the maintenance page test and the gate parity test.
2. **Router + CSP:** `just e2e-ci`. The CI stack now runs `Caddyfile.prod`, so every test fails on a CSP violation and
   `security-router.spec.ts` checks the headers and the refused paths.
3. **Production stack:** `just prod-smoke`, which is healthy within 5 min, gives 404 on private paths, has the header
   set, and serves the maintenance page with status 503 when web is stopped. Then run `just prod-smoke --unsafe`
   (5 planted unsafe settings, each refused) and `just prod-smoke --rollback` (back to healthy within 2 min).
4. **Gate on clean Linux:** in a fresh `ubuntu:24.04` container with Docker-in-Docker, or in WSL `moc-ci`, holding
   only Docker, git and `just`: `git clone … && just gate`. It should pass on the branch. Then plant 4 faults on a
   throwaway branch (a failing test, a lint error, a missing migration, a stale client): each one fails the gate and
   names its step.
5. **Budgets:** `just lcp-compare main` (advisory). CI Lighthouse decides.
6. **Email (if the Owner's Brevo account exists):** start the production stack with the Brevo `EMAIL_URL` and the
   test sender, sign up with a Gmail address, and check that the code arrives within 60 s and not in spam.
   Otherwise this is owed to Part B.

Record every result in `validation.md`.

## Part B: on the server (server agent; logged in home-cloud `docs/07-coordination.md`)

1. Gate VM: `just gate` on the tested commit passes.
2. First deploy (`docs/runbooks/production-deploy.md`): `build-prod` → backup → `migrate-prod` → `up-prod` →
   `setup-site` → create the Admin with 2FA → `grant_role`.
3. The public URL is served through the tunnel (after the domain exists; before that, the private S10 address).
4. Restore drill: restore into `moc_restore_test`, then `just restore-check …` shows PASS.
5. Stop `web`. The uptime alert reaches the Owner within 5 minutes, and visitors see the maintenance page.
6. `just rollback <previous tag>` is healthy within 2 minutes.
