# syntax=docker/dockerfile:1
# Deploy-gate toolbox (slice 014, research R1): every gate check runs in this one pinned image, so the gate VM
# needs only Docker, git and `just`. Built by scripts/gate/gate.sh, which passes the versions from the repo:
#   PLAYWRIGHT_VERSION  = apps/web @playwright/test (lockfile), so the browsers match the tests
#   PNPM_VERSION        = root package.json "packageManager"
# Docker Compose runs on the host (its bind mounts need host paths); this image never talks to Docker.
ARG PLAYWRIGHT_VERSION=1.64.1
FROM mcr.microsoft.com/playwright:v${PLAYWRIGHT_VERSION}-noble

ARG PNPM_VERSION=12.16.1
ARG NODE_MAJOR=24
ARG PYTHON_VERSION=3.13

# Same uv pin as apps/api/Dockerfile
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /uvx /usr/local/bin/

ENV UV_PYTHON_INSTALL_DIR=/opt/uv-python \
    UV_LINK_MODE=copy \
    UV_CACHE_DIR=/cache/uv \
    PNPM_HOME=/opt/pnpm \
    PATH="/opt/pnpm:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    CI=true

# ffmpeg: video pipeline tests and the E2E test clips; libraqm0: Hindi preview cards (slice 008)
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg libraqm0 git curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# The Playwright image ships a Node LTS; the gate must use the CI major (NODE_VERSION in ci.yml).
RUN set -eu; have="$(node -p 'process.versions.node.split(".")[0]')"; \
    if [ "$have" != "$NODE_MAJOR" ]; then \
      curl -fsSL "https://deb.nodesource.com/setup_${NODE_MAJOR}.x" | bash - \
      && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*; \
    fi; node --version

RUN corepack enable --install-directory /opt/pnpm \
    && corepack prepare "pnpm@${PNPM_VERSION}" --activate \
    && pnpm --version \
    && uv python install "${PYTHON_VERSION}" \
    && git config --system --add safe.directory '*'

WORKDIR /work
