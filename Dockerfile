# syntax=docker/dockerfile:1
#
# Multi-stage build for todomad: a single container running the FastAPI
# backend that also serves the built React frontend at `/`. Stage 1 builds
# the frontend; stage 2 is the runtime Python image with the BE source and
# the FE dist copied in. One image, one port (8000), one volume (`/data`).

# ---------------------------------------------------------------------------
# Stage 1: frontend build (Vite → frontend/dist/)
# ---------------------------------------------------------------------------
FROM node:22-alpine AS fe-build

WORKDIR /app/frontend

# Copy lockfiles first so `npm ci` reuses its install layer until lockfiles
# change. Source-only edits don't invalidate node_modules.
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

# Now bring in the rest of the FE source and produce the static bundle.
COPY frontend/ ./
RUN npm run build


# ---------------------------------------------------------------------------
# Stage 2: Python runtime
# ---------------------------------------------------------------------------
FROM python:3.13-slim AS runtime

# Pin uv to the same minor series as the local dev install (`uv 0.11.8`).
# `:0.11` floats within the patch series for security fixes but keeps the
# build reproducible against a known major.minor.
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv

# Create the non-root user up front so subsequent `COPY --chown` writes go
# directly to the final ownership without a trailing `chown -R` that would
# rewrite every file's metadata into a final layer. V1 is loopback-only, but
# a non-root user is cheap defense-in-depth. The host UID is overridden at
# runtime by `user:` in `docker-compose.yml` — see the bind-mount notes there.
RUN adduser --system --no-create-home --uid 1001 app && mkdir -p /data && chown app /data

WORKDIR /app

# Same layer-caching discipline as stage 1: lockfile + sync first, source second.
# `--no-install-project` skips building todomad itself (the source isn't here
# yet) and just installs locked deps into /app/.venv. PYTHONPATH=/app/src
# below makes `from todomad...` resolve without an editable install.
COPY --chown=app:nogroup backend/pyproject.toml backend/uv.lock backend/.python-version ./
RUN uv sync --frozen --no-dev --no-install-project && chown -R app /app/.venv

# Backend source — copied after the dep install so source-only edits don't
# bust the install layer.
COPY --chown=app:nogroup backend/src/ ./src/

# Built frontend from stage 1. WORKDIR=/app + default TODOMAD_STATIC_DIR
# of `frontend/dist` resolves here.
COPY --chown=app:nogroup --from=fe-build /app/frontend/dist ./frontend/dist

USER app

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH="/app/src" \
    PYTHONUNBUFFERED=1 \
    TODOMAD_DB_PATH="/data/todomad.db" \
    TODOMAD_SETTINGS_PATH="/data/settings.json" \
    TODOMAD_CORS_ORIGINS=""

EXPOSE 8000

CMD ["uvicorn", "todomad.main:app", "--host", "0.0.0.0", "--port", "8000"]
