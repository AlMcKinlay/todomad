# Story 1.6: Containerization & Smoke Test

Status: ready-for-dev

## Story

As the builder,
I want a single-container Docker deployment that bundles the built frontend with the FastAPI backend on one port,
so that I can `docker compose up` once and start the 7-day daily-use trial — the success criterion that determines whether todomad has actually landed.

## Acceptance Criteria

1. **Multi-stage `Dockerfile` at the repo root.** Stage 1 (`node:22-alpine`) sets `WORKDIR /app/frontend`, copies `frontend/package.json` + `frontend/package-lock.json`, runs `npm ci`, copies the rest of `frontend/`, runs `npm run build` to produce `/app/frontend/dist/`. Stage 2 (`python:3.13-slim`) installs `uv` from the official `ghcr.io/astral-sh/uv` image (or via pip, dev's choice), sets `WORKDIR /app`, copies `backend/pyproject.toml backend/uv.lock backend/.python-version`, runs `uv sync --frozen` (production deps only — dev deps not needed at runtime), copies `backend/src/` into `/app/src/`, copies `frontend/dist/` from stage 1 into `/app/frontend/dist/`, sets `PYTHONPATH=/app/src`, exposes port 8000, and ends with `CMD ["uvicorn", "todomad.main:app", "--host", "0.0.0.0", "--port", "8000"]` (run via `uv run` if uv-managed, OR with `PATH` updated to include `/app/.venv/bin`). Default env vars set in the image: `TODOMAD_DB_PATH=/data/todomad.db`, `TODOMAD_SETTINGS_PATH=/data/settings.json`, `TODOMAD_CORS_ORIGINS=` (empty — FE/BE share an origin in this container, so no cross-origin allow-list is needed).

2. **`docker-compose.yml` at the repo root.** Defines a single service `todomad` that builds from the local `Dockerfile`, exposes port `8000:8000`, mounts `./data:/data` (host `./data` → container `/data`, so `todomad.db` and `settings.json` survive `docker compose down`), and sets the same three env vars (`TODOMAD_DB_PATH`, `TODOMAD_SETTINGS_PATH`, `TODOMAD_CORS_ORIGINS`) explicitly to override anything baked into the image (operators must see the values plainly, not buried in the Dockerfile).

3. **`main.py` mounts the built frontend at `/`.** `backend/src/todomad/main.py` adds a `StaticFiles` mount on `/` that serves the directory configured by `config.static_dir()`. The mount uses `html=True` so navigating to `http://host:8000/` returns `index.html` (and so does any path that resolves to a directory). The mount is registered **after** `app.include_router(tasks_router, prefix="/api")` so `/api/*` routes always take precedence over the static file router. If the configured directory does not exist (dev mode without a built FE), the mount is **skipped** rather than crashing app startup — this preserves dev workflow and keeps `import todomad.main` side-effect-free for tests.

4. **`config.py` exposes `static_dir()` with a documented default.** Add `def static_dir() -> str:` to `backend/src/todomad/config.py` returning `os.getenv("TODOMAD_STATIC_DIR", "frontend/dist")`. Document the default path is **relative to the runtime CWD** — in the container this resolves to `/app/frontend/dist` because `WORKDIR /app`; locally it resolves relative to wherever `uvicorn` is invoked, which means dev mode running `uvicorn` from `backend/` will compute `backend/frontend/dist`, fail the existence check, and skip the mount (correct fallback behaviour). Operators wanting an absolute path set `TODOMAD_STATIC_DIR=/path/to/dist`.

5. **A clean `docker compose up --build` boots end-to-end.** From a checkout with **no `./data/` directory**, running `docker compose up --build` (a) builds both stages successfully, (b) starts the container with the lifespan migration runner creating `./data/todomad.db` (via the volume mount — file is owned by the host's `./data/` after the run), (c) serves `http://localhost:8000/` with the React app HTML, (d) serves `http://localhost:8000/api/docs` with the FastAPI OpenAPI page, (e) emits no error logs during the boot sequence.

6. **Tasks persist across container restart (FR35).** With the container running, capture a task via the form at `http://localhost:8000/`. Run `docker compose down` and `docker compose up`. Refresh the page. The captured task is still present (proves the host volume mount preserved the SQLite file across container lifecycle).

7. **The HTTP API works through the container.** While the container is running, `curl 'http://localhost:8000/api/tasks?now=2026-04-29T14:00:00&device=desktop'` returns 200 with a JSON array; each task carries `is_actionable` and `reason_chip` per Story 1.4's contract. `curl -X POST http://localhost:8000/api/tasks -H 'Content-Type: application/json' -d '{"title":"smoke"}'` returns 200 with the created task.

8. **`.dockerignore` is sane.** `.dockerignore` excludes `node_modules/`, `.venv/`, `data/`, `tests/`, `.git/`, `__pycache__/`, `*.log`, `.env`, `.DS_Store`, `dist/`. (Already in place from Story 1.1; verify no drift.)

9. **Backend test suite still 92/92 green.** `cd backend && uv run pytest -q` passes. Architecture seam tests (NFR-A1, NFR-A2, NFR-A5) continue green — adding `StaticFiles` to `main.py` does not introduce SQL keywords, actionability logic, or chip text. `uv run ruff check .` exits 0; `uv run ruff format --check .` exits 0.

10. **Frontend test suite still 36/36 green.** `cd frontend && npm test`, `npm run lint`, `npm run build` all exit 0. Story 1.5's component/view/architecture-seam tests untouched.

11. **Story 1.1's `Dockerfile`/`docker-compose.yml` deferred-work item closes itself.** Update `_bmad-output/implementation-artifacts/deferred-work.md` to mark "No `Dockerfile` or `docker-compose.yml`" as CLOSED by Story 1.6 (strikethrough or explicit annotation). Other Story-1.1 deferred items unrelated to containerization remain.

12. **Smoke commands captured in the Dev Agent Record's Debug Log.** Record the actual output of `docker compose up --build`, the `curl` commands from AC7, and the restart-persistence test from AC6. The dev runs these for real — no fabrication.

## Tasks / Subtasks

- [ ] **Task 1: Add `static_dir()` to `backend/src/todomad/config.py`** (AC: 4)
  - [ ] After the existing `cors_origins()` function, add `def static_dir() -> str:` returning `os.getenv("TODOMAD_STATIC_DIR", "frontend/dist")`.
  - [ ] Add a one-line docstring/comment explaining the default is CWD-relative and the dev-mode fallback (mount skipped if path missing).
  - [ ] No tests required (lazy env-var read; covered by AC5/AC6 smoke).

- [ ] **Task 2: Mount StaticFiles in `backend/src/todomad/main.py`** (AC: 3, 9)
  - [ ] Import: `from pathlib import Path`, `from fastapi.staticfiles import StaticFiles`.
  - [ ] **After** `app.include_router(tasks_router, prefix="/api")`, add:
    ```python
    _static_path = Path(config.static_dir())
    if _static_path.is_dir():
        app.mount("/", StaticFiles(directory=str(_static_path), html=True), name="static")
    ```
  - [ ] **Order matters.** The mount on `/` is broad (it catches everything not already routed). FastAPI checks routes in registration order, so the API router (registered first) wins for `/api/*`, and the static mount handles the rest. If you swap the order, every `/api/*` request will return `index.html`. Do not move it.
  - [ ] The `html=True` flag makes StaticFiles serve `index.html` at the directory root (`GET /`) and on directory paths. It does NOT do SPA-fallback routing (unknown paths still 404). That's fine — Story 1.5 has only one route (`/`); SPA fallback is owned by Story 2.1 when `/upcoming` lands.
  - [ ] **Skip if missing.** Wrapping the mount in `if _static_path.is_dir():` keeps dev mode (`uvicorn --reload` from `backend/` with no FE build) working — the path resolves to `backend/frontend/dist` which doesn't exist, so the mount is skipped and `/` returns 404, which is correct for "no UI built." In the container, `WORKDIR /app` and the path resolves to `/app/frontend/dist`, which exists because stage 1 built it. No tests need to mock this — the test suite uses `TestClient(app)` which doesn't hit the static mount in current coverage.
  - [ ] Update the module docstring's "Story 1.6 will add a `StaticFiles` mount" sentence to past tense / present-tense reality.
  - [ ] Verify `cd backend && uv run pytest -q` still passes 92/92. Verify `uv run pytest tests/test_architecture.py` still passes 3/3 (StaticFiles import doesn't introduce SQL keywords or chip text or visibility logic).

- [ ] **Task 3: Author the multi-stage `Dockerfile` at repo root** (AC: 1)
  - [ ] Stage 1 (`fe-build`): `FROM node:22-alpine AS fe-build` → `WORKDIR /app/frontend` → `COPY frontend/package.json frontend/package-lock.json ./` → `RUN npm ci` → `COPY frontend/ ./` → `RUN npm run build`. Order matters: copy lockfiles + run `npm ci` BEFORE copying the rest, so layer caching reuses the install when only source changes.
  - [ ] Stage 2 (`runtime`): `FROM python:3.13-slim AS runtime`. Bring in `uv` via `COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv` (smallest, official, fastest install). Then `WORKDIR /app` → `COPY backend/pyproject.toml backend/uv.lock backend/.python-version ./` → `RUN uv sync --frozen --no-dev` (production deps only; dev deps like `pytest`/`ruff` not needed at runtime). Then `COPY backend/src/ ./src/` and `COPY --from=fe-build /app/frontend/dist /app/frontend/dist`.
  - [ ] Set runtime env: `ENV PATH="/app/.venv/bin:$PATH"` (so `uvicorn` resolves), `ENV PYTHONPATH="/app/src"` (so `from todomad...` works without a `pip install -e .`), `ENV TODOMAD_DB_PATH="/data/todomad.db"`, `ENV TODOMAD_SETTINGS_PATH="/data/settings.json"`, `ENV TODOMAD_CORS_ORIGINS=""`. The `TODOMAD_STATIC_DIR` env var is NOT set — it defaults to `frontend/dist` which resolves to `/app/frontend/dist` because `WORKDIR /app`.
  - [ ] `EXPOSE 8000` (documentation; doesn't actually publish the port — that's compose's job).
  - [ ] `CMD ["uvicorn", "todomad.main:app", "--host", "0.0.0.0", "--port", "8000"]`. Use exec form (JSON array), not shell form, so Python is PID 1 and signal handling works for `docker compose down`.
  - [ ] Do NOT install `--reload` flags. Do NOT install `--workers > 1` for V1 (single-user, single-process is correct).
  - [ ] Optional but encouraged: a non-root user (`RUN adduser --system --no-create-home app && chown -R app /app && USER app`). V1 single-user / loopback / no public exposure means root is technically OK, but a non-root user is a 4-line investment that doesn't hurt.

- [ ] **Task 4: Author `docker-compose.yml` at repo root** (AC: 2)
  - [ ] Single service `todomad`. Build from `.` (Dockerfile in repo root). Map `8000:8000`. Mount `./data:/data` (left side is host path, right is container path; this is the persistence boundary).
  - [ ] Set the three env vars explicitly in the compose file (mirror what's in the Dockerfile, but compose values win — operators see them in plain sight without `docker inspect`):
    ```yaml
    environment:
      TODOMAD_DB_PATH: /data/todomad.db
      TODOMAD_SETTINGS_PATH: /data/settings.json
      TODOMAD_CORS_ORIGINS: ""
    ```
  - [ ] No `restart: unless-stopped` for V1 — operator runs `docker compose up`/`down` manually.
  - [ ] No external networks, no other services, no healthcheck (deferred — `/healthz` is a future V2 add per architecture).
  - [ ] Compose schema: do NOT use the legacy `version: '3'` top-level key (deprecated as of Compose v2). Just `services:` directly.

- [ ] **Task 5: Verify `.dockerignore`** (AC: 8)
  - [ ] Read `.dockerignore` (already exists from Story 1.1). Confirm it excludes: `node_modules/`, `.venv/`, `data/`, `tests/`, `.git/`, `**/__pycache__/`, `*.log`, `.env`, `.DS_Store`, `dist/`. If anything's missing, add it.
  - [ ] **Why `dist/` is in `.dockerignore`:** stage 1 builds `frontend/dist/` *inside* the image; if the host happens to have a stale local build, we don't want it shipped into stage 1 and overwriting the fresh build. Belt-and-braces.
  - [ ] **Why `tests/` is in `.dockerignore`:** runtime image doesn't need tests; reduces image size and surface area.

- [ ] **Task 6: Update `backend/.env.example` if needed** (AC: 4)
  - [ ] Check if `TODOMAD_STATIC_DIR` should be documented. Current consensus: don't document it in `.env.example` because the default works in both dev (path missing → mount skipped) and prod (path resolved relative to `/app`). Adding it to `.env.example` would suggest operators *should* set it, which they shouldn't. Skip this task if you agree; otherwise add a commented-out hint.

- [ ] **Task 7: Run the smoke test end-to-end** (AC: 5, 6, 7, 12)
  - [ ] Pre-step: ensure no stale state. Run `docker compose down` (no-op if nothing running), and confirm there's no host `./data/` directory yet (or `rm -rf ./data` if there is — capture this in the debug log so the test starts from genuinely clean).
  - [ ] `docker compose up --build` from the repo root. Capture the build output (stage 1 npm ci + npm run build, stage 2 uv sync, copy steps). Confirm exit code 0 from the build, then the uvicorn startup log shows `Uvicorn running on http://0.0.0.0:8000`.
  - [ ] In a second terminal: `curl -fsS http://localhost:8000/ -o /dev/null -w "%{http_code}\n"` → expect 200. Capture.
  - [ ] `curl -fsS http://localhost:8000/api/docs -o /dev/null -w "%{http_code}\n"` → expect 200. Capture.
  - [ ] `curl -X POST http://localhost:8000/api/tasks -H 'Content-Type: application/json' -d '{"title":"smoke","time_window":"afternoon","device":"any"}'` → expect 200, JSON with `id`. Capture.
  - [ ] `curl 'http://localhost:8000/api/tasks?now=2026-04-29T14:00:00&device=desktop'` → expect 200, array including the task with `is_actionable: true, reason_chip: null`. Capture.
  - [ ] `docker compose down` → container stops. Confirm `./data/todomad.db` exists on the host.
  - [ ] `docker compose up` (no `--build`) → container restarts. Repeat the GET — task is still there. Capture.
  - [ ] `docker compose down` → cleanup.
  - [ ] All output captured in Dev Agent Record → Debug Log References. **Don't fabricate.**

- [ ] **Task 8: Close the Story 1.1 deferred-work item** (AC: 11)
  - [ ] Edit `_bmad-output/implementation-artifacts/deferred-work.md`. Find the entry under "Deferred from: code review of story-1-1" titled **"No Dockerfile or docker-compose.yml"**. Strikethrough the title and append `— **CLOSED by Story 1.6**`.
  - [ ] No other entries change.

- [ ] **Task 9: Final verification** (AC: 9, 10)
  - [ ] BE: `cd backend && uv run pytest -q` → 92/92 green. `uv run ruff check . && uv run ruff format --check .` → both 0.
  - [ ] FE: `cd frontend && npm test && npm run lint && npm run build` → all 0. Tests still 36/36.
  - [ ] Architecture seam tests: re-run `cd backend && uv run pytest tests/test_architecture.py -v` → 3/3 (NFR-A1, A2, A5 all green; the new `from fastapi.staticfiles import StaticFiles` import in main.py doesn't trigger any forbidden patterns).
  - [ ] `git status` shows: 1 new file (`Dockerfile`), 1 new file (`docker-compose.yml`), 2 modified (`backend/src/todomad/main.py`, `backend/src/todomad/config.py`), plus the story file + sprint-status.yaml + deferred-work.md updates. No frontend code changes.

## Dev Notes

### What this story is — and isn't

This is the bow on Epic 1. Stories 1.1–1.5 built the system; 1.6 packages it. After this story ships, you can `docker compose up` from a clean checkout and run a 7-day daily-use trial — the success criterion the PRD pins as "the moment todomad has actually landed."

This story does NOT implement:
- Healthchecks / `/healthz` — V2 (architecture says no monitoring in V1)
- HTTPS / TLS / reverse proxy — V2 (gated on V2 auth per NFR-S2/S3)
- Multi-worker / gunicorn / hypercorn — V1 is single-user, single-process (NFR-P4: no concurrent-user requirements)
- CI/CD pipeline — explicit V1 stance per architecture
- A Postgres swap — repository-layer seam keeps this a single-file change when it lands
- SPA-fallback routing for unknown paths — owned by Story 2.1 when `/upcoming` lands; for 1.6 there's only `/`, so plain StaticFiles + `html=True` is enough

If you find yourself reaching for any of those, stop.

### Architecture pinning

Per the Architecture document (line 309–321):
- **One container, one port (8000), one mounted volume (`./data` → `/data`)**
- **Configuration via env vars only** — three of them: `TODOMAD_DB_PATH`, `TODOMAD_SETTINGS_PATH`, `TODOMAD_CORS_ORIGINS`. (Story 1.6 adds an optional fourth: `TODOMAD_STATIC_DIR`, which most operators will never set.)
- **`docker run -v ./data:/data -p 8000:8000 todomad` is the entire deploy command** — compose is convenience.
- **Stage 1 = `node:22-alpine` + `npm ci && npm run build`. Stage 2 = `python:3.13-slim` + `uv sync --frozen` + copy `backend/src/` + copy `frontend/dist/` from stage 1**.

The dev should treat this as authoritative. If a choice (e.g., `node:24-alpine` because it just shipped) seems better, it isn't — keep alignment.

### Why `WORKDIR /app` and `COPY backend/src/ ./src/`

The runtime image is structurally:
```
/app/
├── pyproject.toml       (dep manifest)
├── uv.lock              (locked deps)
├── .python-version      (3.13)
├── .venv/               (created by `uv sync`)
├── src/
│   └── todomad/         (code from backend/src/todomad/)
└── frontend/
    └── dist/            (built FE from stage 1)
```

`PYTHONPATH=/app/src` makes `from todomad.main import app` resolve. `WORKDIR /app` makes `static_dir()`'s default `frontend/dist` resolve correctly.

We don't `pip install -e .` or `uv pip install .` because the source is just copied in — `PYTHONPATH` is the simpler seam and matches `pyproject.toml`'s existing `pythonpath = ["src"]` pytest config.

### `uv` in the container

The simplest way to get `uv` into a Python image is to `COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv`. This grabs the official uv binary from its own image without an apt/pip install step. Faster than `pip install uv` and doesn't need `apt-get update`.

`uv sync --frozen` reads `uv.lock` and installs the exact pinned versions. Add `--no-dev` to skip dev-group deps (`pytest`, `ruff`, `httpx`) — they're not needed at runtime.

After `uv sync`, the project venv lives at `/app/.venv/`. Set `PATH="/app/.venv/bin:$PATH"` so `uvicorn` resolves without invoking `uv run`. (You *could* use `CMD ["uv", "run", "uvicorn", ...]` but the extra layer of indirection isn't worth it for a single command.)

### Layer caching strategy

Slow-changing things first, fast-changing things last:

```
Stage 1 (FE build):
  COPY package.json package-lock.json    ← changes rarely
  RUN npm ci                              ← reuses install layer until lockfile changes
  COPY . .                                ← changes every commit
  RUN npm run build                       ← cheap, runs every time

Stage 2 (runtime):
  COPY pyproject.toml uv.lock .python-version  ← changes rarely
  RUN uv sync --frozen --no-dev                 ← reuses install layer until lockfile changes
  COPY backend/src/ ./src/                       ← changes every commit
  COPY --from=fe-build /app/frontend/dist ...    ← changes when FE changes
```

If you copy everything before installing deps, every commit invalidates the install layer and rebuilds take minutes instead of seconds. Don't.

### Order of `app.mount` and `app.include_router` (load-bearing)

FastAPI checks routes in registration order. `app.mount("/", StaticFiles(...))` registers a catch-all that matches every path that hasn't already been routed. If it's registered BEFORE `app.include_router(tasks_router, prefix="/api")`, then `/api/tasks` will be intercepted by the static mount and return `index.html` instead of the API response.

The current main.py order:
1. `add_middleware(CORSMiddleware, ...)` — middleware, runs on every request
2. `include_router(tasks_router, prefix="/api")` — API routes register first
3. (NEW in 1.6) `app.mount("/", StaticFiles(...))` — static catch-all registers last

Keep this order. There is no test that catches an inversion (`TestClient` only hits the API), so this rule is enforced by code review and dev discipline.

### `html=True` semantics

`StaticFiles(directory=..., html=True)` does two things:
1. When the request path resolves to a directory (e.g., `/`), serve `index.html` from that directory.
2. Returns a friendly response on 404 instead of plain text.

It does NOT do SPA-fallback routing — i.e., it does NOT serve `index.html` for unknown paths like `/foo/bar`. That's a separate concern owned by Story 2.1 when React Router has a second route (`/upcoming`) and FE deep-links need to resolve. For 1.6, `/` is the only FE route and `html=True` is sufficient.

If a future story needs SPA fallback, the canonical FastAPI pattern is a custom `@app.exception_handler(404)` that returns `FileResponse('index.html')` for non-`/api/*` paths. That's out of scope here.

### `static_dir()` default behaviour — three modes

| Mode | CWD | `static_dir()` returns | Resolves to | Mount? |
|---|---|---|---|---|
| Container (Dockerfile) | `/app` | `frontend/dist` | `/app/frontend/dist` ✓ exists | Yes |
| Local dev (`uvicorn --reload` from `backend/`) | `backend/` | `frontend/dist` | `backend/frontend/dist` ✗ missing | No (skipped) |
| Operator override | any | env value | absolute path | Yes if exists |

The dev-mode skip is *intentional*. Without it, every dev would have to either build the FE or set an env var to start the BE — a friction tax for no win (FE devs use Vite's HMR at `:5173`, not the static-served version).

### Smoke test must be RUN, not asserted in code

Story 1.6's ACs 5–7 require actually running `docker compose up --build` and capturing real output. There is no automated test for "the container actually starts." The dev runs the commands, captures the output in the Debug Log, and proves it works. This is non-negotiable per AC12: **don't fabricate**.

If `docker` or `docker compose` is unavailable on the dev's machine, halt the story and ask. Don't simulate the smoke test.

### Tests stay in scope of their own machine

Backend pytest (92 tests) runs from `backend/` against a tmp SQLite (no Docker). Frontend Vitest (36 tests) runs from `frontend/` against happy-dom (no Docker). Adding `StaticFiles` to `main.py` should not break either suite. Verify before claiming done.

The architecture seam tests (`test_architecture.py`) run a regex grep on `backend/src/todomad/`. Adding `from fastapi.staticfiles import StaticFiles` to `main.py` introduces no SQL keywords, no actionability function definitions, no chip text — all three should stay green.

### Anti-patterns the dev agent will be tempted by — DON'T

- **Don't add a `version: '3'` top-level key to `docker-compose.yml`.** Deprecated in Compose v2; emits a warning. Just `services:` directly.
- **Don't use `:latest` for the base images.** Pin to `node:22-alpine` and `python:3.13-slim` (matching architecture and `.python-version`). `:latest` floats and produces non-reproducible builds.
- **Don't run multiple workers** (`--workers 4`, gunicorn, etc.). V1 is single-user, single-process. `uvicorn ... --workers 1` (default) is correct.
- **Don't mount the source directory** as a volume (`./backend:/app/src`) for "easier dev". The container is for production-like runs; dev mode runs uvicorn locally with `--reload`. Mixing the two breaks layer caching and blurs the seam.
- **Don't add a healthcheck** in this story (architecture says no V1 monitoring). When V2 adds `/healthz`, the compose `healthcheck:` section can be added then.
- **Don't add a `restart: unless-stopped` policy.** V1 is operator-driven manual `up`/`down`. Auto-restart obscures real failures.
- **Don't put `uv sync` AFTER copying the source.** The install layer must be cacheable across source-only changes. Lockfile copy + sync first, source copy after.
- **Don't omit `--frozen` from `uv sync`.** The container build must use the locked deps from `uv.lock` exactly. Without `--frozen`, uv will resolve fresh and may pull a newer version, breaking reproducibility.
- **Don't include dev deps in the runtime image** (`uv sync` without `--no-dev`). `pytest`, `ruff`, `httpx` aren't needed to run the server; they bloat the image.
- **Don't COPY `backend/.env`** into the image. Env vars are set via Dockerfile `ENV` (defaults) or compose `environment:` (overrides). Baking `.env` into the image is a security smell and `.dockerignore` already excludes it — keep it that way.
- **Don't COPY `backend/tests/`** into the image. Runtime image runs the server, not tests; `.dockerignore` excludes them.
- **Don't COPY `frontend/node_modules/` or `frontend/dist/` from the host.** `.dockerignore` excludes them; stage 1 produces a fresh `frontend/dist/`. Don't fight this.
- **Don't add `--reload` to the runtime CMD.** Reload is for dev only; it watches the source tree for changes, which a production container doesn't have (source is baked in).
- **Don't change `PYTHONPATH` to point at `/app/backend/src` or similar.** The Dockerfile copies `backend/src/` to `/app/src/`, so `PYTHONPATH=/app/src` is what makes `from todomad import ...` work. Don't introduce a parallel `backend/` subdirectory in the image.
- **Don't move the `app.mount` call** to before the `include_router` call. (See "Order of mount and include_router" — load-bearing.)
- **Don't pin to `python:3.13.X-slim` with a patch version** unless you have a reason. `python:3.13-slim` floats within the 3.13.x series and gets security patches automatically. The `.python-version` pin is for `uv` to know what to install in dev; it doesn't have to match the Docker tag exactly.
- **Don't add a `package.json` `engines` field** to force Node 22 — `node:22-alpine` in the Dockerfile is enough; CI would honour it but we have no CI in V1.
- **Don't use BuildKit-specific syntax** (`--mount=type=cache`, etc.) unless you need it. Plain Dockerfile + `docker compose build` works on any Docker daemon ≥20.x; BuildKit cache mounts speed up rebuilds but add complexity. V1 doesn't need them.

### Testing standards

- Backend tests: `cd backend && uv run pytest -q`. Should be **92** tests (Story 1.5 added zero BE tests). If your number is different, something drifted.
- Frontend tests: `cd frontend && npm test`. Should be **36** tests.
- Architecture seam tests: `cd backend && uv run pytest tests/test_architecture.py -v`. **3** tests, all green.
- Smoke test: not a unit test; requires Docker. AC12 captures the output in the debug log.

### Latest tech information

- **Python 3.13-slim**: `python:3.13-slim` (Debian-based) is the canonical small Python image. Alpine variants exist but cause issues with binary wheels (musl vs glibc); slim is the right call for V1.
- **Node 22 LTS**: `node:22-alpine` is fine for the FE build because the build output is static files (no runtime Node). Alpine's small size matters less in a build stage that's discarded post-copy.
- **uv**: project already uses uv for local dev. The `ghcr.io/astral-sh/uv:latest` image is the official distribution; `COPY --from=...` is the recommended way to bring uv into a Python image. uv 0.5+ supports `--frozen` and `--no-dev` flags as documented.
- **FastAPI 0.136.x**: `fastapi.staticfiles.StaticFiles` is stable since 0.x. The `html=True` flag is the recommended pattern for serving SPA index.html. No breaking changes since Story 1.4's pin (`>=0.136.1`).
- **Docker Compose v2**: schema v2 is current. `version:` key is deprecated; just declare `services:` directly. `docker compose` (space, plugin) is the supported invocation; `docker-compose` (hyphen, legacy v1) is end-of-life but still installed by Rancher Desktop / Docker Desktop. Use `docker compose` in commands.

### Previous story intelligence

**From Story 1.5 (FE):**
- `frontend/dist/` is produced by `npm run build` (which runs `tsc -b && vite build`). Output is `dist/index.html`, `dist/assets/index-*.css`, `dist/assets/index-*.js`. No source maps in production by default; that's fine.
- The Vite dev proxy (`server.proxy: { '/api': 'http://localhost:8000' }`) is only used in dev (`npm run dev`). Production-built bundle in `dist/` is plain static files; it talks to whatever serves it (the FastAPI StaticFiles mount on the same port — no CORS gymnastics needed).
- `frontend/package.json` has `"build": "tsc -b && vite build"`. The Dockerfile invokes this via `npm run build` — same command, no shortcut.

**From Story 1.4 (BE API):**
- `main.py` already uses the lifespan context manager for migrations. No additional startup wiring is needed in 1.6 — just the StaticFiles mount.
- `config.py` already exposes `db_path()`, `settings_path()`, `cors_origins()` as functions (lazy env-var reads). 1.6 adds `static_dir()` in the same style.
- The CORS allow-list defaults to `http://localhost:5173` for dev. In the container, FE/BE share an origin (both at `:8000`), so CORS doesn't apply — set `TODOMAD_CORS_ORIGINS=""` to suppress. `.env.example` already documents this; the compose file makes it explicit at deploy time.

**From Story 1.1 (project init):**
- `.dockerignore` shipped without container files; deferred-work item for "No Dockerfile or docker-compose.yml" explicitly named Story 1.6 as owner. AC11 closes that item.
- `backend/.python-version` pins `3.13`. The Dockerfile's `python:3.13-slim` matches.

### Project structure notes

- Repo root will gain `Dockerfile` and `docker-compose.yml` — the only two new files at the project root in this story.
- `backend/src/todomad/main.py` and `backend/src/todomad/config.py` are the only modified Python files.
- The `data/` directory at repo root is NOT created by this story (it's gitignored anyway). It comes into being on first `docker compose up` because of the `./data:/data` volume mount; Docker creates host directories for bind mounts.
- No frontend changes. No new tests.

### References

- [Epics: Story 1.6 acceptance criteria](_bmad-output/planning-artifacts/epics.md) — original Given/When/Then ACs (epics.md:539–585)
- [Architecture: Infrastructure & Deployment](_bmad-output/planning-artifacts/architecture.md#infrastructure--deployment) — Dockerfile shape, compose pattern, env vars, CMD (architecture.md:309–321)
- [Architecture: Project Structure — Dockerfile / docker-compose.yml at repo root](_bmad-output/planning-artifacts/architecture.md#complete-project-directory-structure) (architecture.md:653–657)
- [Architecture: Build process — multi-stage, layer caching](_bmad-output/planning-artifacts/architecture.md#development-workflow-integration) (architecture.md:919–946)
- [Architecture: Production runtime path](_bmad-output/planning-artifacts/architecture.md#development-workflow-integration) (architecture.md:941–947)
- [PRD: NFR-S1, NFR-S2 — V1 deployment posture (loopback / private network only)](_bmad-output/planning-artifacts/prd.md)
- [Story 1.4 implementation](_bmad-output/implementation-artifacts/1-4-task-crud-api-and-list-endpoint-with-predicate-annotation.md) — lifespan migration runner, CORSMiddleware, router registration order
- [Story 1.5 implementation](_bmad-output/implementation-artifacts/1-5-now-view-with-task-capture-edit-complete-and-delete.md) — `frontend/dist/` build output, Vite proxy (dev only), `frontend/package.json` `build` script
- [Story 1.1 implementation](_bmad-output/implementation-artifacts/1-1-project-initialization-and-architecture-seam-tests.md) — `.dockerignore` already in place, `.python-version` pin
- [Deferred work — "No Dockerfile or docker-compose.yml"](_bmad-output/implementation-artifacts/deferred-work.md) — Story 1.1's deferred item, owned by 1.6
- [FastAPI StaticFiles docs](https://fastapi.tiangolo.com/tutorial/static-files/) — `html=True` semantics, mount ordering
- [uv Docker patterns](https://docs.astral.sh/uv/guides/integration/docker/) — `COPY --from=ghcr.io/astral-sh/uv` recipe
- [Compose v2 schema](https://docs.docker.com/compose/compose-file/) — no `version:` key, `services:` direct

## Dev Agent Record

### Agent Model Used

claude-opus-4-7[1m]

### Debug Log References

### Completion Notes List

### File List
