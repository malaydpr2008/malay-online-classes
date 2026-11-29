# Runbook: Google and Facebook sign-in

The "Continue with Google / Facebook" buttons only appear once their keys are in `.env`. The
site works fine without them: email sign-up is always available. Do this once for each
environment: dev (`http://localhost:8080`) and later production (`https://<your-domain>`).

Redirect URIs (use your real site URL in production):
- **Google:** `http://localhost:8080/accounts/google/login/callback/`
- **Facebook:** `http://localhost:8080/accounts/facebook/login/callback/`

## Google (about 10 minutes)
1. Open <https://console.cloud.google.com/>, create a project (e.g. *Malay Online Classes*), and select it.
2. **APIs & Services → OAuth consent screen**:
   - User type **External** → app name, support email, logo (optional), developer contact.
   - Scopes: `openid`, `.../auth/userinfo.email`, `.../auth/userinfo.profile` (nothing else).
   - While in *Testing*, add your own Google accounts as test users. **Publish** the app before launch (basic scopes don't need Google review).
3. **APIs & Services → Credentials → Create credentials → OAuth client ID**:
   - Application type: **Web application**.
   - Authorized JavaScript origins: `http://localhost:8080` (and your production URL later).
   - Authorized redirect URIs: the Google URI above.
4. Copy the **Client ID** and **Client secret** into `.env`:
   ```
   GOOGLE_CLIENT_ID=...apps.googleusercontent.com
   GOOGLE_CLIENT_SECRET=...
   ```
5. `just dev-up`, open `/auth/login`. "Continue with Google" appears; sign in with a test user.

## Facebook (about 15 minutes; a business verification may be needed before launch)
1. Open <https://developers.facebook.com/apps/> → **Create app** → use case **Authenticate and request data from users with Facebook Login** → app type **Consumer**.
2. **Facebook Login → Settings**:
   - Valid OAuth Redirect URIs: the Facebook URI above.
   - Enforce HTTPS is required in production; localhost works for development.
3. **App settings → Basic**: add the privacy policy URL (`<site>/legal/privacy`), the terms URL (`<site>/legal/terms`) and a user data deletion instructions URL (`<site>/legal/privacy`: Facebook wants a public page; it refused the signed-in `/me/privacy` on 2026-11-16). Copy the **App ID** and **App secret** into `.env`:
   ```
   FACEBOOK_APP_ID=...
   FACEBOOK_APP_SECRET=...
   ```
4. Permissions: only `email` and `public_profile` (standard access, no review needed).
5. Switch the app to **Live** before launch. Some people hide their email on Facebook. Our site then asks them for an email and confirms it with a code; this is expected behaviour.

## Production (slice 014; needs the domain, home-cloud R11 and R12)
Production keys are separate apps (or separate OAuth clients) from the dev ones, created by the Owner and kept
**only** in the server's `/etc/moc/prod.env`. Never type them on the development PC (home-cloud D16).
- **Google:** in the same project, create a second OAuth client (Web application) with
  - Authorized JavaScript origins: `https://<domain>`
  - Authorized redirect URIs: `https://<domain>/accounts/google/login/callback/`
  - then **OAuth consent screen → Publish app** (basic scopes need no Google review).
- **Facebook:** Valid OAuth Redirect URIs `https://<domain>/accounts/facebook/login/callback/`; privacy
  `https://<domain>/legal/privacy`, terms `https://<domain>/legal/terms`, data deletion instructions
  `https://<domain>/legal/privacy` (a public page; `/me/privacy` is refused); then **Publish**. On 2026-11-16 Meta
  kept Publish disabled until **Business verification** was done for the Owner's app.
- **Server:** put `GOOGLE_CLIENT_ID/SECRET` and `FACEBOOK_APP_ID/SECRET` in `/etc/moc/prod.env`, then
  `just up-prod <current tag>`. Empty values simply hide the buttons, so the site can launch without them.
- **Check on the live site:** both buttons on `/auth/login`; a first sign-in with each creates an account.

## Checks
- **Buttons:** `/auth/login` shows a button for each provider whose keys are set.
- **New user:** first sign-in creates an account. Admin → Consent records shows a record with `source = google/facebook`.
- **Existing user:** signing in with a provider whose (verified) email matches an existing account links to it. `/me/security` lists both sign-in methods.
- **If something fails:**
  - "redirect_uri_mismatch" (Google) or "URL blocked" (Facebook): the redirect URI doesn't exactly match. Check the trailing slash and http vs https.
  - The button is missing: the key is empty in `.env`, or the stack wasn't restarted (`just dev-up`).

## Secrets
The client secrets are credentials. Keep them in `.env` only (never commit them; the pre-commit hook blocks `.env` files); in production only in the server's `/etc/moc/prod.env`. Rotate them in the provider console if they leak.
