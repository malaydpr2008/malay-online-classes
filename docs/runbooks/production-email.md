# Runbook: production email (Brevo)

The site sends sign-up codes, password resets, account notices, the instructor's question emails and admin
alerts. In production they go through **Brevo's free plan** (owner's choice, 2026-11-10; home-cloud request R10):
300 emails a day over SMTP, no card. The app needs only two variables in the server's `/etc/moc/prod.env`.
Production refuses to start with a test mail setup (console, file, memory, Mailpit, `localhost`, `*.local`) or a
sender that isn't on the site's own domain.

## 1. Create the account (Owner, about 10 minutes)

1. Sign up at <https://www.brevo.com/> with the owner's email. Choose the **Free** plan; no card is needed.
2. Brevo may review a new account before it can send. Answer its questions plainly: a free education
   website sending transactional emails (sign-up codes, password resets) to people who signed up themselves.
3. **Settings → SMTP & API → SMTP tab → Generate a new SMTP key.** Name it `malay-online-classes-prod`.
   Note the **login** shown on that page (an address like `xxxx@smtp-brevo.com`) and the **key**.
   Give both to the server agent's machine only: type them into `/etc/moc/prod.env` at the server's own
   keyboard. Never paste them on the development PC, in a chat, an issue or a commit.

## 2. Authenticate the sender domain (needs the domain, home-cloud R11)

Without this, Gmail and others send the codes to spam or reject them.

1. Brevo → **Senders, Domains & Dedicated IPs → Domains → Add a domain**: the site's domain.
2. Brevo shows DNS records. Add them at Cloudflare (DNS tab), exactly as shown:
   - the **Brevo code** TXT record (proves you own the domain),
   - the **DKIM** record(s) (Brevo signs every email),
   - **SPF**: one TXT record on the root, `v=spf1 include:spf.brevo.com ~all`. If an SPF record exists already,
     add `include:spf.brevo.com` to it; a domain must have only one SPF record.
   - **DMARC**: TXT on `_dmarc`, start with `v=DMARC1; p=none; rua=mailto:<owner's address>`.
3. Press **Authenticate** in Brevo; all checks should turn green (DNS can take up to an hour).
4. Add the sender `no-reply@<domain>` (Senders tab), name **Malay Online Classes**.
5. After two weeks of clean DMARC reports, change DMARC to `p=quarantine`.

## 3. Production variables (Server)

```
EMAIL_URL=smtp+tls://<Brevo SMTP login>:<Brevo SMTP key>@smtp-relay.brevo.com:587
DEFAULT_FROM_EMAIL=Malay Online Classes <no-reply@<domain>>
```

If the login or key contains `@`, `:` or `/`, URL-encode it (`@` → `%40`). Restart `api`, `worker` and `beat`
(`just up-prod <current tag>`).

## 4. Test

1. On the live site, sign up with a Gmail address you can read. The code should arrive within a minute.
2. In Gmail open the email → ⋮ → **Show original**: SPF, DKIM and DMARC must all say **PASS**.
3. Check it isn't in Spam. If it is, re-check step 2.

## Limits and failures

- **300 emails a day.** Each sign-up sends one or two. If the limit is reached, Brevo refuses the rest of the
  day: the worker retries five times (10 s to about 3 min), then logs `email <id> gave up … (SMTPDataError)`
  with masked addresses (`a***@example.com`). The person can try signing in again later, which sends a new code. If this happens
  often, Brevo's paid plans or a second provider are a variable change only (`EMAIL_URL`), no code change.
- **Provider down:** the same retries; nothing else on the site is affected.
- **Where to look:** `docker logs moc-prod-worker-1 | grep "email "` on the server; Brevo → **Transactional →
  Logs** shows every accepted, delivered, bounced or blocked email.
