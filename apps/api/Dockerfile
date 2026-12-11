# syntax=docker/dockerfile:1
# Malay Online Classes API — targets: dev (hot reload) and prod (gunicorn). Build context: apps/api

# ---- search model (slice 010, research R4): pinned multilingual-e5-small int8 ONNX, sha256-checked ----
FROM python:3.13-slim AS model
COPY search/fetch_model.sh /tmp/fetch_model.sh
RUN --mount=type=cache,target=/cache sh /tmp/fetch_model.sh /cache/e5-small     && mkdir -p /opt/models/e5-small && cp /cache/e5-small/* /opt/models/e5-small/

FROM python:3.13-slim AS base
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /uvx /usr/local/bin/
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    MEDIA_ROOT=/srv/media \
    EXPORTS_ROOT=/srv/exports
# libraqm0: HarfBuzz text shaping for Hindi preview cards (slice 008, research R1); Pillow loads it at runtime
# libpango, libharfbuzz-subset0: PDFs with Hindi (slice 025, research R8); WeasyPrint loads them at runtime
RUN apt-get update && apt-get install -y --no-install-recommends libraqm0 libpango-1.0-0 libpangoft2-1.0-0 \
    libharfbuzz-subset0 && rm -rf /var/lib/apt/lists/*
# uid/gid 999 pinned: tusd runs as the same user, so both can write the shared uploads volume (004)
RUN groupadd --system --gid 999 app && useradd --system --uid 999 --gid app --create-home app \
    && mkdir -p /srv/media /srv/uploads /srv/exports /srv/video-originals \
    && chown app:app /srv/media /srv/uploads /srv/exports /srv/video-originals
COPY --from=model /opt/models /opt/models
WORKDIR /app

# ---- dev: deps only in the image; source is bind-mounted at /app ----
FROM base AS dev
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --group dev --no-install-project
ENV DJANGO_SETTINGS_MODULE=config.settings.dev
USER app
EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

# ---- prod: deps + source baked in ----
FROM base AS prod
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --group prod --no-install-project
COPY --chown=app:app . .
# admin assets (Django + Wagtail) served by WhiteNoise; build-time settings need no real secrets or DB
RUN DJANGO_SETTINGS_MODULE=config.settings.base DJANGO_SECRET_KEY=collectstatic-only     DATABASE_URL=sqlite:///:memory: python manage.py collectstatic --noinput --verbosity 0
ENV DJANGO_SETTINGS_MODULE=config.settings.prod
USER app
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--config", "python:config.gunicorn", "--bind", "0.0.0.0:8000", "--access-logfile", "-"]

# ---- video workers (slice 004, research R4): ffmpeg only where transcoding runs ----
FROM dev AS video-dev
USER root
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
USER app

FROM prod AS video
USER root
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
USER app
CMD ["nice", "-n", "10", "celery", "-A", "config", "worker", "-l", "INFO", "-Q", "video", "-c", "1"]
