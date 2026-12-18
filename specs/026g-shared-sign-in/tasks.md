# Tasks: One shared sign-in for all Malay Online Classes sites (slice 026g)

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md),
[contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: required (constitution III: every story gets pytest; US1, US2 and US4 also get Playwright).

Paths are from the repo root. `api/` = `apps/api/`, `web/` = `apps/web/`.

## Phase 1: Setup

- [X] T001 Add `allauth.idp.oidc` to `INSTALLED_APPS`; set `IDP_OIDC_ADAPTER = "accounts.oidc.adapter.OIDCAdapter"`, `IDP_OIDC_PRIVATE_KEYS` parsed from `OIDC_PRIVATE_KEYS` (base64 JSON list; dev/CI fall back to `config/settings/oidc_test_key.pem`), and `OIDC_TEST_SITE` (default `False`) in `api/config/settings/base.py`
- [X] T002 [P] Generate the TEST-ONLY RSA-2048 key `api/config/settings/oidc_test_key.pem` (header comment "TEST ONLY: refused in production") and add `OIDC_PRIVATE_KEYS=`, `OIDC_TEST_SITE`, `OIDC_TEST_SITE_SECRET` to `.env.example`, `infra/docker/compose.ci.yml` (CI: `OIDC_TEST_SITE=True`) and `infra/docker/.env.prod.example` (`OIDC_PRIVATE_KEYS` only, marked secret)
- [X] T003 Refuse in `api/config/settings/prod.py`: an empty `OIDC_PRIVATE_KEYS`, a key whose fingerprint equals the test key, and `OIDC_TEST_SITE=True` (raise `ImproperlyConfigured`)
- [X] T004 Mount the provider in `api/config/urls.py`: our `SharedAuthorizationView` on `identity/o/authorize` **before** `include("allauth.idp.urls")`; plus `api/v1/auth/sites/<slug:client_id>/` and (only when `OIDC_TEST_SITE`) `accounts/test-site/`
- [X] T005 [P] Route `/.well-known/openid-configuration`, `/.well-known/jwks.json` and `/identity/*` to the API in the `@api` matcher of `infra/docker/caddy/Caddyfile.prod` and `Caddyfile.dev`; add `https://community.malayonlineclasses.in` to production `form-action`, and the dev address to the dev file
- [X] T006 Add `ConsentRecord.via_site = CharField(max_length=100, blank=True, default="")` in `api/accounts/models.py` and its migration (`just makemigrations accounts`); run `just migrate` (it also creates the provider's tables)
- [X] T007 [P] The fake site registers itself as `devsite` on first use (`accounts/oidc/testsite.py` `ensure_client`, only while `OIDC_TEST_SITE`; secret `OIDC_TEST_SITE_SECRET`); no recipe needed

## Phase 2: Foundational (blocks every story)

- [X] T008 [P] Write `api/accounts/oidc/sites.py`: address rules (exact URLs only, no wildcards; `https://` required in production, `http://` allowed only outside production), `client_for(client_id)`, `redirect_allowed(client, uri)`, `site_origin(client)`
- [X] T009 [P] Write `api/accounts/oidc/log.py`: `outcome(client_id, user_id, result, reason)` → one console line `oidc site=… user=… result=ok|refused reason=…`; never a code, token, secret or email
- [X] T010 Write the management command `api/accounts/management/commands/oidc_site.py` (`add|list|show|set-secret|remove`; `add` is idempotent; `--secret-stdin` or a generated secret printed once; scopes `openid profile email`; type confidential; grant `authorization_code`; response `code`; `skip_consent=True` unless `--outside`; `show` never prints the secret) with tests in `api/accounts/tests/test_oidc_commands.py`
- [X] T011 [P] Write the management command `api/accounts/management/commands/oidc_key.py` (`new [--from-env]`: prints a new `OIDC_PRIVATE_KEYS` value with an RSA-2048 key `issued_at` now appended; writes no file) with a test in `api/accounts/tests/test_oidc_commands.py`
- [X] T012 Write `api/accounts/oidc/adapter.py` `OIDCAdapter.get_claims`: exactly `sub` (`str(user.pk)`), `email` + `email_verified: true` only when the primary address is verified, `name` (`get_full_name()`), `picture` (absolute avatar URL, omitted when none), `locale` (`preferred_language`); test `api/accounts/tests/test_oidc_claims.py` pins the key set for id_token and userinfo (FR-008)
- [X] T013 Write `api/accounts/oidc/views.py` `SharedAuthorizationView(AuthorizationView)`: for a visitor who isn't signed in, check the client and the exact `redirect_uri` first (bad → `idp/oidc/error.html`, 400, no redirect, `log.outcome refused`); store `request.session["oidc_site"]`; redirect to `/{locale}/auth/login?next=<authorize URL>` (locale from `ui_locales`, else the language cookie), or to `/{locale}/auth/site/google?next=<authorize URL without provider>` when `provider=google`; a session user who isn't active → `access_denied`; otherwise defer to allauth; log `ok` when a code is issued
- [X] T014 Write `SiteInfoView` (`GET /api/v1/auth/sites/{client_id}/` → `{id, name, url}`, 404 unknown, anonymous throttle) in `api/accounts/oidc/views.py` with drf-spectacular schema; `just gen-client`
- [X] T015 [P] Write the fake requesting site `api/accounts/oidc/testsite.py` (`/accounts/test-site/`: "Sign in" link to authorize with `state`/`nonce`, passes `provider` and `ui_locales` from its own query; `callback/` exchanges the code with `OIDC_TEST_SITE_SECRET`, checks state/nonce and the ID token against the JWKS, and shows the claims as a definition list; "Sign out" link to `/identity/o/logout`); 404 unless `OIDC_TEST_SITE`
- [X] T016 [P] Write the bilingual templates `api/accounts/templates/idp/oidc/error.html`, `logout.html` and `authorization_form.html` (plain HTML with inline token colours, no script; language from `ui_locales`, else the user's `preferred_language`; strings in Django's i18n with the Hindi `.po` entries)
- [X] T017 Write the provider basics test `api/accounts/tests/test_oidc_flow.py`: discovery (`issuer`, endpoints under `/identity/o/`), the JWKS has the test key, and a full code flow with the test client (authorize → code → token → userinfo) for a signed-in member
- [X] T018 [P] Add `getSite(clientId)` to `web/src/lib/sites.ts` (generated client) and `requestLoginCode(email)` / `confirmLoginCode(code)` to `web/src/lib/auth.ts` (headless `auth/code/request`, `auth/code/confirm`)

**Checkpoint**: the provider answers, one site can be registered, and a signed-in member gets a code.

## Phase 3: User Story 3 - The owner controls which sites may use the sign-in (P1)

**Goal**: only registered sites and exact addresses; owner sites without a consent screen; a changed secret refuses the old one.
**Independent test**: `pytest accounts/tests/test_oidc_sites.py`.

- [X] T019 [US3] Test in `api/accounts/tests/test_oidc_sites.py`: unknown `client_id` and unregistered `redirect_uri` (both signed in and not) → 400 page and no `Location` header; `skip_consent` site → straight redirect; `--outside` site → consent form; `set-secret` → the old secret is refused at the token address; `prompt=none` signed out → `error=login_required`
- [X] T020 [US3] Make T019 pass (`views.py`, `sites.py`); check that allauth's `RATE_LIMITS` defaults apply to the token address

## Phase 4: User Story 2 - Sign in by email from another site (P1)

**Goal**: an email code with no password everywhere (Q4), an optional password at sign-up, and the plain screen for other sites.
**Independent test**: E2E `e2e/shared-sign-in.spec.ts` "email" cases on the CI stack.

- [X] T021 [US2] Set `ACCOUNT_LOGIN_BY_CODE_ENABLED = True`, `ACCOUNT_LOGIN_BY_CODE_TIMEOUT = 15 * 60`, `ACCOUNT_LOGIN_BY_CODE_MAX_ATTEMPTS = 5`, `ACCOUNT_SIGNUP_FIELDS = ["email*", "password1"]` in `api/config/settings/base.py`; make `SignupForm` and the headless sign-up accept no password in `api/accounts/forms.py`
- [X] T022 [US2] Tests in `api/accounts/tests/test_login_by_code.py`: code sign-in for a verified account; the same answer and no email for an unknown address (enumeration); 5 wrong tries end the code; 15-minute expiry; sign-up without a password → verification code → signed in with an unusable password; existing password sign-in unchanged; update `test_signup_login.py` only where the password was required
- [ ] T023 [US2] Main site web: "Email me a code" on `/auth/login` and the optional password on `/auth/signup` in `web/src/components/auth/forms.tsx`; the code step inside `LoginForm` ("If an account uses this email, a code is on its way. New here? Create your account"); messages `auth.login.code*` in `web/messages/en.json` and `hi.json`; update `web/e2e/auth-email.spec.ts` only where the password was required (FR-015)
- [X] T024 [US2] Plain screen: `web/src/components/auth/SiteFlowCard.tsx` used by `/auth/{login,signup,verify,callback}` (language switch, no header/footer/tab bar via one `data-plain-screen` CSS rule; "Sign in to **{site}**" with your Malay Online Classes account; Google; email with password or code; reads `client_id` from `next`, which must start with `/identity/o/authorize`, otherwise the normal card) using the kit and the forms from T023; messages `auth.site.*` in both languages
- [X] T025 [US2] Record the site on new accounts: `on_signed_up` in `api/accounts/signals.py` sets `ConsentRecord.via_site` from `request.session.pop("oidc_site", "")`; test in `api/accounts/tests/test_oidc_consent.py`
- [ ] T026 [US2] E2E `web/e2e/shared-sign-in.spec.ts`: from `/accounts/test-site/` (en and `ui_locales=hi`) sign up by name + email + code (Mailpit) → back on the test site with the claims; an existing member signs in by code; a wrong code shows the usual message; Back on the plain screen leaves nothing half made. Add the plain `/auth/login?next=<authorize URL>` to `web/e2e/helpers/routes.ts` (axe sweep)

## Phase 5: User Story 1 - One click on another site's Google button (P1)

**Goal**: `provider=google` sends a signed-out member on to Google; a signed-in member comes straight back.
**Independent test**: pytest redirect test + E2E with the `dummy` provider.

- [X] T027 [US1] Hand-off page `web/src/app/[locale]/(site)/auth/site/google/page.tsx`: shows only "Opening Google…" (both languages) and at once starts the headless provider POST with `callback_url=/auth/callback?next=<authorize URL>`, reusing the start code from `web/src/components/auth/social.tsx`; a `<noscript>` button for no-JS
- [X] T028 [US1] Test in `api/accounts/tests/test_oidc_flow.py`: `provider=google` signed out → redirect to `/auth/site/google?next=…` (Hindi with `ui_locales=hi`), and the authorize URL in `next` no longer has `provider`; signed in → code at once (SC-002); a bad request with `provider=google` → error page, never the hand-off
- [X] T029 [US1] Check the web callback in `web/src/components/auth/social.tsx` passes `next` (an `/identity/o/authorize…` path) through `safeNext` and navigates with `window.location.assign`; add a unit test in `web/tests/unit/` that `safeNext` keeps such a path with its query
- [ ] T030 [US1] E2E in `web/e2e/shared-sign-in.spec.ts`: `?provider=dummy` hand-off reaches the provider page and returns signed in (dummy provider, as `auth-social.spec.ts`); a member already signed in on the main site returns with no input in under 3 s; a staff member with TOTP is asked for the code before returning (FR-007); the same address signed in by the dummy provider and by email code gives the test site the same `sub` (SC-003), and the provider's verified email joins the existing account instead of making a second one (US1-3)

## Phase 6: User Story 4 - Blocking, deleting and signing out reach every site (P2)

**Goal**: blocked, deleted and unverified accounts are refused; the sign-out asks about the main site, in the member's language.
**Independent test**: `pytest accounts/tests/test_oidc_accounts.py` + E2E sign-out.

- [X] T031 [US4] Tests in `api/accounts/tests/test_oidc_accounts.py`: blocked (`is_active=False`) → no code (signed-in session dropped; userinfo with an older token refused); deletion grace → sign-in through the plain screen cancels the deletion and sends the existing email; unverified address → can't finish; claims of an unverified primary omit `email`
- [X] T032 [US4] Make T031 pass in `api/accounts/oidc/views.py` (the inactive check) with no change to `AccountAdapter.pre_login`
- [ ] T033 [US4] E2E in `web/e2e/shared-sign-in.spec.ts`: "Sign out" on the test site → the main site's page asks "also sign out of Malay Online Classes?" (en and hi) → both answers return to the test site; "yes" also ends the main-site session

## Phase 7: Polish and cross-cutting

- [X] T034 [P] Terms and privacy line (Q3, FR-014): add the approved sentence (en) and its Hindi version to `api/cms/seed_content.py` `LEGAL`, raise `LEGAL_VERSION` to `1.1` with `"1.0"` in `LEGAL_REPLACED` (published by the next deploy's `setup_site`); update `api/cms/tests/test_seed.py`
- [X] T035 [P] Docs: `docs/04-roles-permissions.md` (allowed sites, what they receive), `docs/09-ops.md` (keys, `oidc_site`, rotation), and a short "Shared sign-in (slice 026g)" section in `CLAUDE.md`; roadmap row 026g in `docs/08-slice-roadmap.md`
- [X] T036 [P] home-cloud request (server, by PR to `docs/07-coordination.md`): put `OIDC_PRIVATE_KEYS` in the website's `secrets.env` and template, register `community` with `oidc_site add … --secret-stdin`, and give the same secret to the community site; Contract: the provider addresses and the new variable
- [ ] T037 Run `just verify`, then `just e2e-ci`; record the measurements (SC-002 time, the claims sample, the refusal tests, the JS budget unchanged) in `specs/026g-shared-sign-in/validation.md`
- [ ] T038 Run the quickstart (`quickstart.md`, dev part) in the dev VM and note the results in `validation.md`
- [ ] T039 Note in `validation.md` that SC-001 (owner's phone: Chrome and WhatsApp's in-app browser) is checked when the community site's spec 007 is live, and carry it as an open item there

## Dependencies and order

- Setup (T001–T007) → Foundational (T008–T018) → US3 (T019–T020) → US2 (T021–T026) → US1 (T027–T030) → US4 (T031–T033) → Polish (T034–T038).
- US3 comes first because it holds the refusal rules every flow relies on. US2 comes before US1 because the
  plain screen (T024) is the base for the Google hand-off (T027). US4 needs only the foundational phase but is
  P2.
- T013 depends on T008, T009; T014 on T013 (same file); T017 on T010–T013; T024 on T018, T023; T027 on T024.

## Parallel examples

- Setup: T002, T005, T007 together after T001.
- Foundational: T008, T009, T011, T015, T016, T018 together; then T010, T012, T013, T014, T017.
- Polish: T034, T035, T036 together.

## Implementation strategy

MVP = Setup + Foundational + US3 + US2: another site can sign members in by email, with the refusals in place.
Then US1 (Google), then US4. Commit after each story (`feat: … (026g USx)`), `just verify --fast` between
stories, and the full `just verify` + `e2e-ci` before the PR gets `full-ci`.
