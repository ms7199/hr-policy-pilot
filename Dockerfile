# syntax=docker/dockerfile:1.7
#
# One Dockerfile, shared base, three targets:
#   base  -> OS, Python, system libs, non-root user        (shared by dev and prod)
#   dev   -> base + all deps incl. dev tools; code mounted  (docker compose, local)
#   prod  -> base + runtime deps + app code only             (CI and production)
#
# Build:  docker build --target prod -t policypilot .
# Dev:    docker compose up   (uses target "dev")

# Python 3.12.16 on Debian bookworm, pinned by digest so the OS never changes silently.
ARG PYTHON_IMAGE=python:3.12-slim-bookworm@sha256:935c3c5b12357a7e10caa9c1e6ca5692344d97cf229832ef584be2cec9fc03df
ARG UV_IMAGE=ghcr.io/astral-sh/uv:0.13.8


# ---------------------------------------------------------------- uv binary
FROM ${UV_IMAGE} AS uv


# ---------------------------------------------------------------- base
FROM ${PYTHON_IMAGE} AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LANG=C.UTF-8 \
    TZ=UTC \
    # Virtualenv lives outside /app so a mounted source folder in dev can't hide it
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    # Hugging Face model cache (mounted as a volume so models download once)
    HF_HOME=/models

# System libraries needed by Docling / OCR (OpenCV runtime deps). Nothing else.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Non-root user. UID 1000 is required by Hugging Face Spaces.
RUN useradd --create-home --uid 1000 app \
    && mkdir -p /app /models /app/storage \
    && chown -R app:app /app /models

WORKDIR /app


# ---------------------------------------------------------------- dev
FROM base AS dev

COPY --from=uv /uv /uvx /usr/local/bin/

# Install all dependencies (including dev tools) from the lockfile only.
# The project code itself is bind-mounted by docker compose, so edits on the Mac
# show up instantly and uvicorn --reload picks them up.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project \
    && chown -R app:app /opt/venv

USER app
EXPOSE 7860
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860", "--reload"]


# ---------------------------------------------------------------- prod deps
FROM base AS prod-deps

COPY --from=uv /uv /usr/local/bin/
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project


# ---------------------------------------------------------------- prod
FROM base AS prod

# Only the ready-made virtualenv is copied; uv and build caches stay behind.
COPY --from=prod-deps /opt/venv /opt/venv
COPY --chown=app:app app ./app
COPY --chown=app:app migrations ./migrations
COPY --chown=app:app alembic.ini ./

USER app
EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=5s --start-period=180s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:7860/health', timeout=3)"

# One worker on purpose: the models live in process memory (~5 GB); more workers
# would load them again each. Scale with more containers instead.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860", "--workers", "1", "--proxy-headers"]
