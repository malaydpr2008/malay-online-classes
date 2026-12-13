# Research: Vidya Setu becomes Shreeji Tutorials (026c)

Each decision: what, why, what else was looked at. Facts are from the code on 2026-12-13 (`main` at `cbb5d5f`).

## R1 · Where the old addresses redirect: the web proxy
**Decision**: `apps/web/src/proxy.ts` answers every old address (`/vidya-setu`, `/setu/…`, `/institutes/…`, each with and
without `/hi`) with one `308` to its new address, keeping the query. The table lives in `src/lib/setu-redirect.ts` (pure
function `setuTarget(pathname)`, as `blog-redirect.ts`), the centre's slug comes from a cached fetch (as
`masterclass-redirect.ts`: 60 s cache, last known value when the API is down).
**Why**: the proxy already does the site's own redirects (masterclass, blog page 1) in one hop with one `Location`
header (Next sends two on an ISR MISS from `permanentRedirect`, which Safari joins). It sees the locale prefix, so one
rule covers both languages.
**Alternatives**: Caddy rewrite rules (both Caddyfiles, no access to the centre's slug, the prod router is shared with the
CI stack: possible but a second place for site logic); `next.config` `redirects()` (no async data, so `/institutes/{centre}`
would need two hops).

## R2 · Routes under `/institute`: static folders beside the CMS catch-all
**Decision**: move the route folders `setu/*` → `institute/work/*` (and `apply`, `invite`, `join`, `my` up one level to
`institute/*`), `vidya-setu` → `institute/for-institutes`, `institutes/[slug]` → `institute/[slug]`; add
`institute/register`. `/institute` itself stays with the CMS catch-all `[[...slug]]` (no `institute/page.tsx`).
`institute/[slug]` resolves in this order: (1) the centre's slug → `permanentRedirect('/institute')` (fallback; the
proxy normally answers first); (2) a CMS page at `/institute/{slug}` (e.g. `gallery`) → the same `CmsPageView` the
catch-all draws (shared loader extracted from the catch-all); (3) an institute's public page; (4) `resolveRedirect` →
`notFound()`.
**Why**: static segments win over the dynamic one, so the service's own pages never depend on data; CMS children stay
editable and keep working at the same addresses.
**Risk**: the catch-all's `generateStaticParams` must stop emitting `/institute/*` paths (they now belong to
`institute/[slug]`, which emits the CMS children of `/institute` itself); a build check (`next build`) and E2E on
`/institute/gallery` prove it. `/institute/gallery/{slug}` (026d) gets no route yet: it answers 404 through the catch-all,
which finds no CMS page there.

## R3 · One table of addresses on each side
**Decision**: Python `setu/addresses.py` (`work(slug, part="")`, `public(slug)`, `join(code="")`, `invite(token)`,
`apply(slug="")`, `my(id)`, `register()`, `RESERVED`) is the only place the API builds a service address
(`notify.py`, `api.py` invite link, `pdf.py` slip QR and printed address, `workspace_views.py` page link). TypeScript
`src/lib/setu/paths.ts` mirrors it for the web's links. Both sides test the same pairs (contracts/addresses.md); a
source test refuses `"/setu` and `/institutes/` literals in both apps outside the redirect table.
**Why**: today the addresses are written in about 40 places; one helper per side makes the move one change and keeps
026d's additions in one place.
**Alternatives**: a shared JSON read by both (one more build input for a table of 12 lines; rejected as heavier).

## R4 · The brand's own centre: a flag on the institute
**Decision**: `setu.Institute.brand_centre` (boolean, default false) with a unique constraint over the true value. Set by
the owner on the institute's staff screen ("This is Shreeji Tutorials' own centre", `setu.run_setu`) or by
`manage.py setu_brand_centre <slug>` (one-off at go-live: `sudo hc-apps manage setu_brand_centre <slug>`), each recorded
in `Record`. Public read `GET /api/v1/setu/centre/` → `{slug, name, registration_open}` or 404.
**Why**: the setu app owns its institutes (ADR-0019; other apps never import its models). A schema change adding one
column is not the data migration ADR-0020 point 4 excludes (no table or row is renamed or moved).
**Alternatives**: a field on the Partner institute record in `institute` (would point across apps at a setu row);
a setting (not editable by the owner, differs between environments).

## R5 · The door on `/institute`: a fixed server strip, no client code
**Decision**: when the CMS page type is `institute` (the brand page only), the route draws `InstituteDoor` (server
component, kit `Card`/`buttonClasses`) between the page's hero and the rest of the body: **Register for a course** (shown
when the centre's `registration_open`), **I have a joining slip** (`/institute/join`), **My Shreeji Tutorials**
(`/institute/work`: the existing list shows the person's institutes, applications and connected students, 026a goes
straight in). Labels in a new `institute.door` namespace (server only).
**Why**: editors' pages are composed once and then only people change them (017), so a new block wouldn't reach the
saved production page; a strip drawn by the route needs no data migration. `/institute/work` already shows each person
what the API says (roles, students), so one entry covers staff, students and parents. No session read on the ISR page
(ADR-0010), no client component (home JS budget).
**Alternatives**: a new CMS block (editors would have to place it); per-person entries revealed by the shell script (a
new session field and shell code on every page for one page's buttons).
**Spec effect**: US2 scenario 3 and FR-009 are met by one entry "My Shreeji Tutorials" for everybody; what it shows
follows the API. The spec is updated accordingly.

## R6 · One namespace under `/institute`
**Decision**: reserved words (`RESERVED` in `setu/addresses.py`: `gallery work apply invite join my for-institutes
register events news centres`) + institute slugs + slugs of child pages of the `InstitutePage` (both languages). Checks:
(a) `setu.services` slug choice and rename refuse reserved words and child page slugs (via
`institute.paths.child_slugs()`, a public function of the `institute` app); (b) the `InstitutePage` child form refuses
reserved words except `gallery` for `InstituteGalleryPage`, and institute slugs (via `setu.addresses.name_taken()`);
(c) `manage.py setu_check_names` lists collisions; `setup_site` runs it and fails its step with an alert when one exists.
**Precedence** while a collision exists (it can only come from data older than this slice): reserved word > CMS page >
institute page, so the door and the gallery never break; the colliding institute page is reachable again once renamed.
**Why**: a deploy can't refuse to serve routes based on data without blocking unrelated releases; alert + defined
precedence keeps the site whole. **Spec effect**: FR-012 reads "report at every deploy and alert; precedence as above".
**Alternatives**: a Django system check on the database (runs before migrations, discouraged).

## R7 · Texts: "Shreeji Tutorials" in Latin letters, and a guard
**Decision**: change the 12 message keys per language that name the service (`common.vidyaSetu` renamed to
`common.shreejiTutorials`), the bot and email texts in `telegram/texts.py` (code, new institute, welcome, paused), the
staff menu label and screens (`setu/wagtail_hooks.py`, `workspace_views.py`, `templates/setu/*.html`), the WhatsApp
invitation text. Wording per FR-002 ("open an institute with Shreeji Tutorials", "welcome to Shreeji Tutorials").
Guard tests: `apps/web/tests/unit/no-old-name.test.ts` (both message files) and `apps/api/setu/tests/test_old_name.py`
(bot/email texts, every template under `setu/templates`, staff labels) refuse `Vidya Setu` and `विद्या सेतु` (exact phrase,
so `विद्यार्थी` passes). PDFs carry no service name today (checked: no match in `setu/templates/setu/pdf`); the guard keeps
it so.
**Why**: the owner's decision; one phrase scan is cheap and catches a later slip.

## R8 · Search engines
**Decision**: `robots.ts` PRIVATE gains `/institute/work`, `/institute/apply`, `/institute/invite`, `/institute/join`,
`/institute/my` (and keeps `/setu` for the redirect); `/institute/for-institutes` keeps `noindex` as `/vidya-setu` did;
`/institute/{slug}` keeps the institute pages' current `noindex` until 031; `/institute/register` is `noindex` (a form).
The sitemap has no service entries today and gains none.

## R9 · Tests that move
**Decision**: E2E specs `setu.spec.ts` and friends use `paths.ts` helpers and start from the renamed menu entries; the
API's `test_apart.py` already walks API URLs (unchanged paths) and keeps passing; a new E2E `institute-door.spec.ts`
walks the door in both languages at 360 px and the old-address table (one hop each, query kept); unit tests for
`setuTarget` (every pattern × locale × query) and for `addresses.py`.

## R10 · Performance
No new client component, provider or dependency; the door is server HTML on one ISR page; the proxy rule is a string
match plus a cached fetch only for `/institutes/*`. The home page is untouched: JS budget, LCP and CLS unchanged
(Lighthouse legs as today).
