# Contract: addresses (026c)

Every row holds in both languages: the Hindi address is the English one with `/hi` in front. "308" means one permanent
redirect, query string kept. `{centre}` is the slug of the institute marked as the brand's own centre (research R4).

## New addresses (served)
| Address | Page | Who | Search |
|---|---|---|---|
| `/institute` | Brand page (CMS) + the door strip | everybody | indexed (as today) |
| `/institute/gallery` | Brand gallery (CMS) | everybody | as today |
| `/institute/gallery/{slug}` | reserved for 026d | 404 | — |
| `/institute/register` | The centre's registration form | everybody (sign-in as the form asks today) | noindex |
| `/institute/{slug}` | A child institute's public page and form | everybody, when its page is live; else 404 | noindex (until 031) |
| `/institute/{centre}` | — | 308 → `/institute` | — |
| `/institute/for-institutes` | What the service is, for institutes (was `/vidya-setu`) | everybody | noindex (until 031) |
| `/institute/work` | My institutes, applications and students (was `/setu`; 026a straight-in kept) | signed in | robots: disallow |
| `/institute/work/{slug}` and `/{part}` | The work area: `people details records courses registrations students students/new students/{id} registrations/{id} form page documents documents/new documents/settings documents/{id} today batches/{id}` | the institute's people (others: 404) | disallow |
| `/institute/apply`, `/institute/apply/{slug}` | Open an institute with Shreeji Tutorials | signed in | disallow |
| `/institute/invite/{token}` | An invitation | signed in | disallow |
| `/institute/join`, `/institute/join/{code}` | Connect with a slip code | signed in | disallow |
| `/institute/my/{id}` | Correct my registration | its sender | disallow |
| `/check`, `/check/{code}` | unchanged | everybody | as today |

## Old addresses (redirected)
| Old | New |
|---|---|
| `/vidya-setu` | 308 `/institute/for-institutes` |
| `/setu` | 308 `/institute/work` |
| `/setu/apply[/{slug}]` | 308 `/institute/apply[/{slug}]` |
| `/setu/invite/{token}` | 308 `/institute/invite/{token}` |
| `/setu/join[/{code}]` | 308 `/institute/join[/{code}]` |
| `/setu/my/{id}` | 308 `/institute/my/{id}` |
| `/setu/{slug}[/{rest…}]` | 308 `/institute/work/{slug}[/{rest…}]` |
| `/institutes/{centre}` | 308 `/institute` |
| `/institutes/{slug}` | 308 `/institute/{slug}` |

Examples (the unit test's table holds all of these and more):
`/hi/setu/acme/students?q=12` → `/hi/institute/work/acme/students?q=12` ·
`/setu/join/AB12CD` → `/institute/join/AB12CD` · `/setu?list=1` → `/institute/work?list=1`.

A trailing slash is removed first as the site does today; the result is still one redirect.

## Reserved names directly under `/institute/`
`gallery` (the brand gallery's own page type may take it), `work`, `apply`, `invite`, `join`, `my`, `for-institutes`,
`register`, and for later slices `events`, `news`, `centres`. Top-level `setu`, `vidya-setu`, `institutes` stay in
`RESERVED_SLUGS`.

## Links the system makes (API side, `setu/addresses.py`)
| Where | Before | After |
|---|---|---|
| Invitation link (`api.py`) | `/setu/invite/{token}` | `/institute/invite/{token}` |
| Approval message | `/setu/{slug}` | `/institute/work/{slug}` |
| Application message | `/setu/apply/{slug}` | `/institute/apply/{slug}` |
| Page published / returned | `/institutes/{slug}`, `/setu/{slug}/page` | `public(slug)` (= `/institute` for the centre), `/institute/work/{slug}/page` |
| Head alerts, people, registrations | `/setu/{slug}…` | `/institute/work/{slug}…` |
| Parent / sender messages | `/setu` | `/institute/work` |
| Slip QR and printed address (`pdf.py`) | `/setu/join` (+ code) | `/institute/join` (+ code) |
| Staff "public page" link (`workspace_views.py`) | `/institutes/{slug}` | `public(slug)` |
