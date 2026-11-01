# ADR-0004 · django-allauth (headless) for authentication
- **Status:** Accepted · 2026-11-02

## Context
We need email registration plus Google and Facebook sign-in for the Next.js web app now and a
React Native app later, using one backend.

## Decision
Use **django-allauth headless** with the `browser` client (session cookie, CSRF) for web and the
`app` client (session token) for mobile. Social providers are Google and Facebook. Email is
verified with a code. Staff accounts use TOTP 2FA (`allauth.mfa`).

## Consequences
+ One mature library for local accounts, social login, verification, password reset and MFA.
+ The RN app can reuse it without new endpoints.
− Facebook login needs a verified Meta app, and Google needs an OAuth consent screen. Both are setup tasks in slice 1.
