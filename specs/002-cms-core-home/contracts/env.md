# Contract: new environment keys (slice 002)

| Key | Used by | Default | Notes |
|---|---|---|---|
| `CMS_REVALIDATE_SECRET` | api (sender), web (receiver) | empty → signal disabled / web rejects | ≥ 32 random chars; the prod guard requires it |
| `WEB_REVALIDATE_URL` | api | `http://web:3000/cms-revalidate` | internal network only |
| `NEXT_PUBLIC_DEV_ROUTES` | web (build) | `false` | `true` in compose.dev and compose.ci: enables `/dev/blocks` |
| `API_INTERNAL_URL` | web (server) | `http://api:8000` | existing; CI Lighthouse job sets `http://127.0.0.1:8000`, `just e2e`/`just lighthouse` set `http://127.0.0.1:8080` |

`.env.example` gains the first three, with comments.
