# ------------------------------------------------------------
# Stage 1: Base/builder layer - Setup Python environment
# ------------------------------------------------------------
FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim AS builder

# Configure environment variables
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy
# Put the project venv OUTSIDE of /src/ so the docker-compose host bind
# mount (`.:/src:cache`) cannot shadow it at runtime. Without this,
# `uv run` in the compose container finds no .venv and rebuilds it on
# every invocation.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv
# pretalx keeps uploads, logs and HTML exports here. Mount a persistent volume
# at /data in production (Coolify: the same host directory for web and worker).
ENV PRETALX_DATA_DIR=/data
ENV PRETALX_FILESYSTEM_STATIC=/opt/staticfiles

# Set working directory
WORKDIR /src/

# Install curl for health checks, procps for pgrep, and gettext so pretalx's
# `rebuild` can compile its translations
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends \
    curl \
    gettext \
    procps

# Install Python dependencies using uv
# Mount only the necessary files (dependency definitions)
# This optimizes layer caching - changes to other files won't invalidate this layer
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync \
        --all-extras \
        --frozen \
        --no-editable \
        --no-install-project

# ------------------------------------------------------------
# Stage 2: Release - Final production image
# ------------------------------------------------------------
FROM builder AS release

# Use SIGINT for stopping the container
# This allows for graceful shutdown and proper cleanup
STOPSIGNAL SIGINT

COPY . /src/

# Install the project with dependencies
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-editable

# Compile translations, collect static files and install pretalx's prebuilt
# frontend bundle (the schedule editor), all without a database or Redis.
RUN DATABASE_URL=sqlite://:memory: SECRET_KEY=build-key PRETALX_NO_INITIAL_LOG=1 \
    uv run --no-sync -m manage rebuild --silent

CMD ["/src/start-web.sh"]

# Worker stage
FROM release AS worker

HEALTHCHECK --interval=30s --start-interval=3s --start-period=15s --timeout=10s --retries=3 \
    CMD ["/src/healthcheck-worker.sh"]

CMD ["/src/start-worker.sh"]

# Web stage (default)
FROM release AS web

HEALTHCHECK --interval=30s --start-interval=2s --start-period=15s --timeout=5s --retries=3 \
    CMD ["/src/healthcheck-web.sh"]

CMD ["/src/start-web.sh"]
