# syntax=docker/dockerfile:1
# Deploy-gate toolbox (slice 014, research R1): every gate check runs in this one pinned image, so the gate VM
# needs only Docker, git and `just`. Built by scripts/gate/gate.sh, which passes the versions from the repo:
#   PLAYWRIGHT_VERSION  = apps/web @playwright/test (lockfile), so the browsers match the tests
#   PNPM_VERSION        = root package.json "packageManager"
# Docker Compose runs on the host (its bind mounts need host paths); this image never talks to Docker.
ARG PLAYWRIGHT_VERSION=1.64.1
FROM mcr.microsoft.com/playwright:v${PLAYWRIGHT_VERSION}-noble

ARG PNPM_VERSION=12.16.1
# The Playwright image ships its own Node (26 in v1.64.1, without corepack); the gate uses the CI major
# (NODE_VERSION in .github/workflows/ci.yml), pinned and checked against nodejs.org's SHA-256 list.
ARG NODE_VERSION=24.18.0
ARG PYTHON_VERSION=3.13

# Same uv pin as apps/api/Dockerfile
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /uvx /usr/local/bin/

ENV UV_PYTHON_INSTALL_DIR=/opt/uv-python \
    UV_LINK_MODE=copy \
    UV_CACHE_DIR=/cache/uv \
    PATH="/opt/node/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    CI=true

# ffmpeg: video pipeline tests and the E2E test clips; libraqm0: Hindi preview cards (slice 008);
# libpango, libharfbuzz-subset0: Hindi PDFs (slice 025)
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg libraqm0 libpango-1.0-0 \
        libpangoft2-1.0-0 libharfbuzz-subset0 git curl ca-certificates xz-utils \
    && rm -rf /var/lib/apt/lists/*

RUN set -eu; \
    cd /tmp; \
    file="node-v${NODE_VERSION}-linux-x64.tar.xz"; \
    curl -fsSLO "https://nodejs.org/dist/v${NODE_VERSION}/${file}"; \
    curl -fsSL "https://nodejs.org/dist/v${NODE_VERSION}/SHASUMS256.txt" | grep " ${file}\$" | sha256sum -c -; \
    mkdir -p /opt/node; \
    tar -xJf "$file" -C /opt/node --strip-components=1; \
    rm "$file"; \
    node --version; \
    npm install -g --prefix /opt/node "pnpm@${PNPM_VERSION}"; \
    pnpm --version; \
    uv python install "${PYTHON_VERSION}"; \
    git config --system --add safe.directory '*'

# The HLS playback specs run in Google Chrome (Playwright's Chromium has no H.264; 004 research R16)
ARG PLAYWRIGHT_VERSION
RUN npx -y "playwright@${PLAYWRIGHT_VERSION}" install --with-deps chrome \
    && rm -rf /var/lib/apt/lists/* /root/.npm

WORKDIR /work

# Router config check (scripts/check-router.sh): the same Caddy image compose runs
COPY --from=caddy:2-alpine /usr/bin/caddy /usr/local/bin/caddy

# Docker CLI + compose plugin: some E2E specs run `manage.py` in the stack's api container
# (e2e/helpers/account.ts). Only the e2e step gets the host's Docker socket.
COPY --from=docker:28-cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker:28-cli /usr/local/libexec/docker/cli-plugins/docker-compose /usr/local/libexec/docker/cli-plugins/docker-compose
