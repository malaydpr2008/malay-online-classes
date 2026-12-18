# Requirements checklist: security and flows (slice 026g)

**Purpose**: check that the written requirements for a sign-in provider are complete, clear and testable, before
tasks. **Depth**: standard (PR reviewer). **Created**: 2026-12-18. Items checked here were checked by the author
against spec, plan, research and contracts; anything left open is listed at the end.

## Requirement completeness

- [x] CHK001 Are the only facts a site receives listed exhaustively, with what is never sent? [Spec FR-008, contracts/oidc.md]
- [x] CHK002 Is it specified how a site is allowed (who registers it, exact return addresses, no wildcards)? [Spec FR-002, data-model]
- [x] CHK003 Are code, token and ID-token lifetimes stated? [contracts/oidc.md § Lifetimes]
- [x] CHK004 Is key storage and rotation (add new before removing old) specified? [Spec FR-011, research R9]
- [x] CHK005 Is the refusal of an unknown site or address required to happen before any sign-in and without a redirect? [Spec US3-1, research R2]
- [x] CHK006 Is what happens to an account made through another site's flow (consent, which site) specified? [Spec Clarifications, data-model `via_site`]
- [x] CHK007 Is the behaviour for a member whose email changes on the main site specified for other sites? [Spec Edge Cases, added]
- [x] CHK008 Is logging specified with what must never be logged? [Spec FR-013, research R8]

## Requirement clarity

- [x] CHK009 Is "owner's own sites" (no consent screen) defined as a per-site setting, not a guess? [Spec FR-003, data-model `skip_consent`]
- [x] CHK010 Is "no main-site page" for Google quantified now that a hand-off moment exists? [Spec FR-004, SC-001, research R3]
- [x] CHK011 Is the "permanent number" defined as never reused and never the email? [Spec FR-008, research R5]
- [x] CHK012 Is the Google hint's name and effect defined for both signed-in and signed-out members? [contracts/oidc.md `provider`]

## Requirement consistency

- [x] CHK013 Do FR-006 (code everywhere) and FR-015 (main site unchanged) agree after Q4? [Spec FR-006, FR-015]
- [x] CHK014 Does SC-005 allow for the sign-up test changes Q4 brings? [Spec SC-005]
- [x] CHK015 Do the enumeration rules (same answer for unknown emails) agree with "a new member signs up by code" (US2-1)? [research R4]

## Scenario and edge-case coverage

- [x] CHK016 Are blocked, deleted, grace-period and unverified accounts each covered? [Spec US4, FR-009, research R6]
- [x] CHK017 Is staff 2FA required on every path, Google included? [Spec FR-007, research R3]
- [x] CHK018 Are in-app browsers and blocked third-party cookies covered (whole-page redirects only)? [Spec Edge Cases]
- [x] CHK019 Is the silent check (`prompt=none`) defined for a site that wants to notice a block? [contracts/oidc.md]
- [x] CHK020 Is the language of every main-site screen in the flow defined? [Spec Edge Cases, contracts `ui_locales`]
- [x] CHK021 Is a Google account whose email differs from an existing code or password account covered? [Spec Edge Cases, added]

## Non-functional

- [x] CHK022 Is the speed of the signed-in return measurable? [Spec SC-002: under 3 s]
- [x] CHK023 Is the effect on the home JS budget bounded? [plan: separate `(plain)` route group]
- [x] CHK024 Is the CSP impact of a cross-site form redirect (sign-out) stated? [research R7, contracts § Proxy]
- [x] CHK025 Is caching of the provider's addresses at Cloudflare addressed? [Spec FR-012, research R10]

## Open (accepted for implementation)

- The Hindi wording of the terms line (Q3) is written during implementation and reviewed with the other Hindi strings.
- Rate limits for the authorize and token addresses are the library's defaults; no number in the spec (low traffic).
