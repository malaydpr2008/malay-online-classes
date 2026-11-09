# syntax=docker/dockerfile:1
# Malay Online Classes web — targets: dev (hot reload) and prod (standalone). Build context: repo root

FROM node:24-slim AS base
ENV PNPM_HOME=/pnpm PATH="/pnpm:$PATH" NEXT_TELEMETRY_DISABLED=1
RUN corepack enable
WORKDIR /repo

# ---- deps: workspace manifests only (cached until a lockfile/manifest changes) ----
FROM base AS deps
COPY package.json pnpm-workspace.yaml pnpm-lock.yaml ./
COPY apps/web/package.json apps/web/
COPY packages/api-client/package.json packages/api-client/
RUN --mount=type=cache,id=pnpm,target=/pnpm/store pnpm install --frozen-lockfile

# ---- dev: source is bind-mounted; node_modules stay in anonymous volumes ----
# Default CMD uses Turbopack (native file events on Linux hosts); compose.dev.yml overrides it
# with the polling webpack dev server for Docker Desktop on Windows.
FROM deps AS dev
# .next must exist (owned by node) so its anonymous volume inherits the right owner
RUN mkdir -p /repo/apps/web/.next && chown -R node:node /repo
USER node
EXPOSE 3000
CMD ["pnpm", "--filter", "web", "dev"]

# ---- build ----
FROM deps AS build
COPY . .
ARG NEXT_PUBLIC_SITE_URL=http://localhost:8080
ARG NEXT_PUBLIC_SHOW_DEV_STATUS=false
ARG NEXT_PUBLIC_DEV_ROUTES=false
# robots.txt and the noindex header are decided at build time (slice 008, R9): on only for production, CI and the tunnel
ARG SEO_INDEXABLE=false
ENV NEXT_PUBLIC_SITE_URL=$NEXT_PUBLIC_SITE_URL NEXT_PUBLIC_SHOW_DEV_STATUS=$NEXT_PUBLIC_SHOW_DEV_STATUS     NEXT_PUBLIC_DEV_ROUTES=$NEXT_PUBLIC_DEV_ROUTES SEO_INDEXABLE=$SEO_INDEXABLE
RUN pnpm --filter web build

# ---- prod: minimal standalone server ----
FROM node:24-slim AS prod
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000
WORKDIR /app
COPY --from=build --chown=node:node /repo/apps/web/.next/standalone ./
COPY --from=build --chown=node:node /repo/apps/web/.next/static ./apps/web/.next/static
COPY --from=build --chown=node:node /repo/apps/web/public ./apps/web/public
USER node
EXPOSE 3000
CMD ["node", "apps/web/server.js"]
