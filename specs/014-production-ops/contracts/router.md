# Contract: production router (`infra/docker/caddy/Caddyfile.prod`)

Listens on `:80` inside the compose network. cloudflared is its only client in production. The CI stack publishes it
on `127.0.0.1:8080`.

## Routes

| Path | Result |
|---|---|
| `/api/v1/internal/*`, `/cms-revalidate*` | 404 |
| `/media/original_images/*`, `/media/documents/*` | 404 |
| `/media/videos/*` | 404 in production (`MOC_SELF_HOSTED_VIDEO=refuse`, default); HLS rules in CI (`serve`) |
| `/media/captions/*` | served with the WebVTT type (small text files, not video; Cloudflare's terms concern video) |
| `/api/*`, `/_allauth/*`, `/accounts/*`, `/admin/*`, `/cms-admin/*`, `/static/*` | api:8000; `/api/*` gets `Cache-Control: private, no-store` unless the API set its own |
| `/og/*` | file from media if drawn, else api:8000 (`immutable` when served from file) |
| `/uploads*` | tusd:8080 |
| `/media/*` (other) | file server; `/media/images/*` `public, max-age=31536000, immutable` |
| everything else | web:3000 |
| upstream error 502/503/504 | `maintenance/index.html`, status 503, `Retry-After: 60`, `Cache-Control: no-store` |

## Headers (every response except `/_next/static/*`)

`Content-Security-Policy` (research R4, exact text), `Strict-Transport-Security: max-age=31536000`,
`X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `X-Frame-Options: SAMEORIGIN`,
`Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), interest-cohort=()`. The `Server`
header is removed.

`/_next/static/*`: no security headers added (they would count against the JS budget and have no effect on scripts).
Next's own `Cache-Control: public, max-age=31536000, immutable` passes through.
