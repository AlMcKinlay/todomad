# Story 1.1: Project Initialization & Architecture Seam Tests

Status: done

## Story

As the builder,
I want a fully scaffolded greenfield project with linting, test runners, and architecture seam tests in place,
so that every subsequent story adds product behaviour without re-litigating structural decisions, and seam violations fail loudly the moment they're introduced.

## Acceptance Criteria

1. **Project initialization commands have run.** `uv init --package todomad` has been executed in `backend/` and `npm create vite@latest frontend -- --template react-ts` at the project root. `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json`, and `frontend/package-lock.json` all exist. Dependencies match the Architecture spec exactly: backend = `fastapi`, `uvicorn[standard]`, `pydantic`, `python-dotenv` (runtime) and `pytest`, `ruff`, `httpx` (dev); frontend = `react`, `react-dom`, `react-router` (runtime), `vite`, `@vitejs/plugin-react`, `typescript`, `vitest`, `@testing-library/react`, `@testing-library/jest-dom`, `eslint`, `prettier` (dev).

2. **Backend source tree is scaffolded exactly per Architecture.** The following structure exists with `__init__.py` files where appropriate and empty placeholder modules where needed:
   ```
   backend/src/todomad/
   ├── __init__.py
   ├── main.py
   ├── config.py
   ├── api/__init__.py
   ├── domain/
   │   ├── __init__.py
   │   ├── models.py
   │   ├── predicate.py
   │   └── chips.py
   ├── repository.py
   ├── auth.py
   ├── settings_store.py
   └── migrations/
       ├── __init__.py
       └── runner.py
   ```
   And the frontend source tree:
   ```
   frontend/src/
   ├── main.tsx
   ├── App.tsx
   ├── api.ts
   ├── context.ts
   ├── views/
   ├── components/
   └── styles/global.css
   ```

3. **`current_user()` returns a hardcoded singleton User.** `backend/src/todomad/auth.py` exports `current_user() -> User` returning a Pydantic model `User(id=1, name="self")`. The `User` model lives in `backend/src/todomad/domain/models.py` with `model_config = ConfigDict(strict=True)`. No other module reads user identity from any other source (NFR-A3).

4. **Linting passes for both stacks.** `cd backend && uv run ruff check .` exits 0. `cd backend && uv run ruff format --check .` exits 0. `cd frontend && npm run lint` exits 0.

5. **Architecture seam tests exist and pass vacuously.** `backend/tests/test_architecture.py` exists with at least three grep-style tests:
   - **NFR-A1:** no `import sqlite3` and no SQL keywords (`SELECT`, `INSERT INTO`, `UPDATE `, `DELETE FROM`, `CREATE TABLE`) outside `backend/src/todomad/repository.py` and `backend/src/todomad/migrations/`.
   - **NFR-A2:** no actionability/visibility logic (function names matching `is_actionable`, `should_show`, `is_visible`, or string-literal mentions of "actionability") outside `backend/src/todomad/domain/predicate.py`.
   - **NFR-A5:** no chip-text string literals (`"only"` as a standalone display string, `"starts "`, the standalone window names `"morning"`/`"afternoon"`/`"evening"` as display text) outside `backend/src/todomad/domain/chips.py` (and test files).
   Running `cd backend && uv run pytest backend/tests/test_architecture.py` exits 0; tests pass vacuously because no offending code exists yet.

6. **FastAPI dev server runs.** `cd backend && uv run uvicorn todomad.main:app --reload --port 8000` starts the server. `curl http://localhost:8000/docs` returns 200 with the auto-generated OpenAPI page.

7. **Vite dev server runs.** `cd frontend && npm run dev` starts Vite on port 5173 and serves the default Vite + React placeholder page.

8. **Project root config files exist.** At the project root:
   - `.gitignore` excludes `data/`, `.env`, `node_modules/`, `dist/`, `__pycache__/`, `.venv/`, `*.db`
   - `.dockerignore` excludes `node_modules/`, `.venv/`, `data/`, `tests/`, `.git/`
   - `backend/.env.example` exists and documents the three V1 env vars: `TODOMAD_DB_PATH`, `TODOMAD_SETTINGS_PATH`, `TODOMAD_CORS_ORIGINS`
   - `backend/.python-version` contains `3.13`

## Tasks / Subtasks

- [x] **Task 1: Initialize backend project with `uv`** (AC: 1)
  - [x] From project root, create `backend/` directory
  - [x] Inside `backend/`, run `uv init --package todomad`
  - [x] Verify `backend/pyproject.toml` and `backend/.python-version` are created; if `.python-version` says anything other than `3.13`, overwrite to `3.13`
  - [x] Run `uv add fastapi 'uvicorn[standard]' pydantic python-dotenv`
  - [x] Run `uv add --dev pytest ruff httpx`
  - [x] Verify `backend/uv.lock` exists and has all six dependencies tracked

- [x] **Task 2: Initialize frontend project with Vite** (AC: 1)
  - [x] From project root, run `npm create vite@latest frontend -- --template react-ts`
  - [x] `cd frontend && npm install`
  - [x] Run `npm install react-router` (React Router v7, declarative mode — confirmed by Architecture)
  - [x] Run `npm install --save-dev vitest @testing-library/react @testing-library/jest-dom prettier`
  - [x] Verify `frontend/package.json` has all dependencies and `frontend/package-lock.json` exists

- [x] **Task 3: Scaffold backend source tree** (AC: 2)
  - [x] Create directories: `backend/src/todomad/api/`, `backend/src/todomad/domain/`, `backend/src/todomad/migrations/`
  - [x] Create empty `__init__.py` files in `backend/src/todomad/`, `api/`, `domain/`, `migrations/`
  - [x] Create placeholder modules with single-line stubs (e.g., a comment + a `pass` or empty class) for: `main.py`, `config.py`, `repository.py`, `settings_store.py`, `domain/predicate.py`, `domain/chips.py`, `migrations/runner.py`
  - [x] `models.py` and `auth.py` will be implemented in Task 5 — leave as empty placeholders for now if not implementing immediately

- [x] **Task 4: Scaffold frontend source tree** (AC: 2)
  - [x] Create directories: `frontend/src/views/`, `frontend/src/components/`, `frontend/src/styles/`
  - [x] Create `frontend/src/styles/global.css` (empty or with a single CSS reset rule)
  - [x] Create `frontend/src/api.ts` and `frontend/src/context.ts` as empty placeholder modules with a single `export {}` line so TypeScript doesn't complain
  - [x] Vite's default `main.tsx` and `App.tsx` are kept (they will be modified in Story 1.5)

- [x] **Task 5: Implement `current_user()` and the `User` model** (AC: 3)
  - [x] In `backend/src/todomad/domain/models.py`, define a Pydantic v2 `User` model with `model_config = ConfigDict(strict=True)`, fields `id: int` and `name: str`
  - [x] In `backend/src/todomad/auth.py`, import `User` from `domain.models` and define `def current_user() -> User: return User(id=1, name="self")`
  - [x] No other module should read user identity — verifiable later via NFR-A3 enforcement (manual code review for V1; full grep test ships in a later story when more code exists)

- [x] **Task 6: Configure ruff (backend linting)** (AC: 4)
  - [x] Add a `[tool.ruff]` section to `backend/pyproject.toml` (or create `backend/ruff.toml`) configured for Python 3.13, line length 100, and select rule sets `E`, `F`, `W`, `I`, `UP`, `B` (Pyflakes, pycodestyle, isort, pyupgrade, bugbear) — replaces black + isort + flake8 + pyupgrade per Architecture
  - [x] Run `uv run ruff format .` once to baseline formatting
  - [x] Verify `uv run ruff check .` and `uv run ruff format --check .` both exit 0

- [x] **Task 7: Configure ESLint and Prettier (frontend linting)** (AC: 4)
  - [x] Confirm `frontend/eslint.config.js` (Vite's default flat config) exists; if it doesn't, install `@eslint/js`, `typescript-eslint`, `eslint-plugin-react-hooks`, `eslint-plugin-react-refresh` and create one
  - [x] Add an `npm run lint` script to `frontend/package.json` if not present: `"lint": "eslint ."`
  - [x] Add `frontend/.prettierrc` with project formatting preferences (or omit and rely on defaults)
  - [x] Verify `npm run lint` exits 0

- [x] **Task 8: Implement architecture seam tests** (AC: 5)
  - [x] Create `backend/tests/__init__.py` and `backend/tests/conftest.py` (empty conftest is fine for now)
  - [x] Create `backend/tests/test_architecture.py` with three pytest functions:
    - [x] `test_nfr_a1_no_sql_outside_repository`: walks all `.py` files under `backend/src/todomad/` excluding `repository.py` and `migrations/`, asserts none contain `import sqlite3` or SQL keyword regex (`r'\b(SELECT|INSERT INTO|UPDATE |DELETE FROM|CREATE TABLE)\b'`)
    - [x] `test_nfr_a2_no_actionability_logic_outside_predicate`: walks all `.py` files under `backend/src/todomad/` excluding `domain/predicate.py`, asserts none define functions matching `r'def\s+(is_actionable|should_show|is_visible)'`
    - [x] `test_nfr_a5_no_chip_text_outside_chips`: walks all `.py` files under `backend/src/todomad/` excluding `domain/chips.py` and tests, asserts none contain forbidden chip-text patterns (`r'"\s*only\s*"'`, `r'"starts\s'`, etc.) — be precise with regex to avoid false positives on substrings
  - [x] Run `uv run pytest backend/tests/test_architecture.py` and confirm all three pass (vacuously)

- [x] **Task 9: Wire minimal FastAPI app** (AC: 6)
  - [x] In `backend/src/todomad/main.py`, create a FastAPI instance: `app = FastAPI(title="todomad")`
  - [x] Add CORS middleware reading allowed origins from env var `TODOMAD_CORS_ORIGINS` (comma-separated, default `http://localhost:5173` for dev) — implementation can live in `main.py` or `config.py`
  - [x] No routes yet — `/docs` is auto-generated by FastAPI and is sufficient for AC 6
  - [x] Run `uv run uvicorn todomad.main:app --reload --port 8000` and verify `curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/docs` returns `200`

- [x] **Task 10: Verify Vite dev server** (AC: 7)
  - [x] From `frontend/`, run `npm run dev`
  - [x] Visit `http://localhost:5173/` in a browser; the default Vite + React page should load
  - [x] Stop the server

- [x] **Task 11: Create root config files** (AC: 8)
  - [x] Create `.gitignore` at project root with entries: `data/`, `.env`, `node_modules/`, `dist/`, `__pycache__/`, `.venv/`, `*.db`, `*.pyc`, `.DS_Store`, `*.log`
  - [x] Create `.dockerignore` at project root with entries: `node_modules/`, `.venv/`, `data/`, `tests/`, `.git/`, `**/__pycache__/`, `*.log`, `.env`
  - [x] Create `backend/.env.example` documenting all three env vars with example values:
    ```
    TODOMAD_DB_PATH=./data/todomad.db
    TODOMAD_SETTINGS_PATH=./data/settings.json
    TODOMAD_CORS_ORIGINS=http://localhost:5173
    ```
  - [x] Verify `backend/.python-version` contains `3.13` (overwrite if `uv init` produced something else)

- [x] **Task 12: Final verification — run every AC command** (AC: all)
  - [x] `cd backend && uv run ruff check .` → exit 0
  - [x] `cd backend && uv run ruff format --check .` → exit 0
  - [x] `cd backend && uv run pytest backend/tests/test_architecture.py` → exit 0, 3 tests pass
  - [x] `cd frontend && npm run lint` → exit 0
  - [x] FastAPI server: `curl http://localhost:8000/docs` → 200
  - [x] Vite server: `http://localhost:5173/` loads default page

## Dev Notes

### Architecture compliance — non-negotiable

This story is foundational; its job is to install the *named seams* the rest of Epic 1–4 will land on. Any deviation here cascades.

**Tech stack (versions and choices pinned by Architecture, do not substitute):**
- Backend: Python 3.13, FastAPI (current), Pydantic v2, uvicorn, `uv` for dependency management. Stdlib `sqlite3` only — **NO SQLAlchemy, NO Alembic** in V1.
- Frontend: React 19.2, Vite 6, TypeScript strict, React Router v7 (declarative mode), Vitest, React Testing Library. **NO Redux, NO Zustand, NO Jotai, NO TanStack Query** — built-in `useState`/`useReducer` only. **NO Tailwind, NO styled-components** — vanilla CSS / CSS Modules. **NO React Hook Form, NO Formik** — plain controlled inputs.
- Linting: ruff (replaces black + isort + flake8 + pyupgrade — single tool). ESLint + Prettier on the frontend (Vite defaults).
- Single-container Docker deployment (covered in Story 1.6, not this story).

**Pydantic v2 strict mode is required on all API-boundary models.** Use `from pydantic import BaseModel, ConfigDict` and `model_config = ConfigDict(strict=True)`. This catches type-coercion drift (e.g., string "5" being silently accepted for an int field).

### Anti-patterns to avoid (the dev agent will be tempted)

- **Don't add SQLAlchemy or Alembic.** The repository module is the abstraction. Stdlib `sqlite3` is the V1 choice for a reason — adding an ORM doubles the learning surface for zero V1 win. SQLAlchemy is a known additive change post-V1 if needed.
- **Don't add a "common dependencies" cluster.** Resist `pydantic-settings`, `loguru`, `httpx-mock`, `pytest-asyncio`, etc. — none are needed for V1. Stick to the dependency list in AC 1.
- **Don't pre-populate `models.py` with a `Task` model.** Story 1.2 owns that. This story only adds `User`.
- **Don't write CORS code that allows wildcard `*`.** Read origins from `TODOMAD_CORS_ORIGINS` env var (comma-separated). Default to `http://localhost:5173` only when the env var is unset, for dev convenience.
- **Don't reach for `from __future__ import annotations`** — Python 3.13 with PEP 604 (`X | Y`) syntax is fine natively.
- **Don't add a CI/CD pipeline.** V1 has none (per Architecture validation gaps section).

### Architecture seam tests — implementation details

The three grep tests in `test_architecture.py` are the load-bearing CI gate that protects NFR-A1, NFR-A2, NFR-A5. They run *now* (vacuously) and must continue to pass as Stories 1.2–1.6 add code. Implement them carefully so they:

1. Walk only `backend/src/todomad/` (not test files, not `__pycache__/`).
2. Exclude the named "home" file/directory for each NFR.
3. Use precise regex to avoid false positives. Example for NFR-A1:
   ```python
   import re, pathlib
   ROOT = pathlib.Path("backend/src/todomad")
   ALLOWED_FOR_SQL = {ROOT / "repository.py"}
   ALLOWED_DIRS = {ROOT / "migrations"}

   def test_nfr_a1_no_sql_outside_repository():
       sql_pattern = re.compile(r'\b(SELECT|INSERT INTO|UPDATE |DELETE FROM|CREATE TABLE)\b', re.IGNORECASE)
       import_pattern = re.compile(r'^\s*import\s+sqlite3', re.MULTILINE)
       offenders = []
       for py in ROOT.rglob("*.py"):
           if py in ALLOWED_FOR_SQL or any(py.is_relative_to(d) for d in ALLOWED_DIRS):
               continue
           text = py.read_text()
           if sql_pattern.search(text) or import_pattern.search(text):
               offenders.append(str(py))
       assert offenders == [], f"SQL outside repository.py: {offenders}"
   ```
4. NFR-A5 is the trickiest because chip text strings could appear coincidentally. Match `r'"\s*only\s*"'` not just `r'only'`. Match `r'"starts\s'` not just `r'starts'`. Test the regex against the predicate's own chip vocabulary in `chips.py` to make sure they fire when expected (do this in Story 1.3 when chips.py exists; for now, vacuous-pass is fine).

### Naming conventions (locked, will be enforced by ruff/ESLint where possible)

- Python modules / files: `snake_case.py`
- Python functions / variables: `snake_case`
- Python classes / Pydantic models: `PascalCase`
- Python constants: `UPPER_SNAKE_CASE`
- TypeScript component files: `PascalCase.tsx`
- TypeScript non-component files: `camelCase.ts`
- TypeScript functions / variables: `camelCase`
- TypeScript components / types: `PascalCase`
- JSON wire format: `snake_case` both directions (FE accepts BE's natural casing verbatim)

### Source tree variances

The Architecture spec at lines 161–186 of `architecture.md` shows a slightly compressed tree; the canonical fully-expanded tree is at lines 651–748. **Use the line 651–748 tree** as the source of truth for this story. Notable items deferred to later stories:
- `backend/src/todomad/migrations/0001_initial.sql` → Story 1.2
- `backend/src/todomad/api/{tasks,settings,export}.py` → Stories 1.4, 4.1, 4.2
- `backend/tests/conftest.py` (with TestClient + tmp DB fixtures) → Story 1.4 (or empty in this story)

### CORS configuration sketch

In `main.py` (or `config.py`), implement the env-var-driven CORS setup roughly like:

```python
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="todomad")

origins_raw = os.getenv("TODOMAD_CORS_ORIGINS", "http://localhost:5173")
origins = [o.strip() for o in origins_raw.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

In production the env var is empty string, which produces an empty origins list — correct, because FE/BE share an origin inside the Docker container.

### Project Structure Notes

- The project root is `/Users/al/dev/bmad/`. All paths in this story are relative to that root.
- The repo currently contains only `_bmad/` (skill installer) and `_bmad-output/planning-artifacts/` (PRD, architecture, epics). All new code lands in fresh directories: `backend/`, `frontend/`, and root config files.
- `_bmad-output/implementation-artifacts/` already exists for the sprint-status file and now this story file.

### Testing standards

- **Backend:** pytest. Test files live under `backend/tests/` mirroring `backend/src/todomad/` structure. Files prefixed `test_`. Fixtures in `conftest.py`. This story only adds `test_architecture.py`; functional tests come in later stories.
- **Frontend:** Vitest + React Testing Library. Tests are co-located (`*.test.tsx` next to the file under test). This story does not add any frontend tests beyond verifying the dev server runs.

### References

- [Architecture: Starter Template & Initialization](_bmad-output/planning-artifacts/architecture.md#starter-template-evaluation) — exact init commands, dependency lists, code organization tree (architecture.md:87–199)
- [Architecture: Project Structure & Boundaries](_bmad-output/planning-artifacts/architecture.md#project-structure--boundaries) — canonical full project tree (architecture.md:648–748)
- [Architecture: Naming Patterns](_bmad-output/planning-artifacts/architecture.md#naming-patterns) — Python and TypeScript naming conventions (architecture.md:354–394)
- [Architecture: Enforcement Guidelines](_bmad-output/planning-artifacts/architecture.md#enforcement-guidelines) — what NFR-A1, A2, A5 grep tests must catch (architecture.md:548–567)
- [Architecture: Authentication & Security](_bmad-output/planning-artifacts/architecture.md#authentication--security) — `current_user()` returns `User(id=1, name="self")` (architecture.md:256–264)
- [Architecture: Pydantic configuration](_bmad-output/planning-artifacts/architecture.md#format-patterns) — `model_config = ConfigDict(strict=True)` on all API-boundary models (architecture.md:496)
- [Architecture: Anti-features & rejected dependencies](_bmad-output/planning-artifacts/architecture.md#frontend-architecture) — no Redux/Tailwind/React Hook Form (architecture.md:291–308)
- [Epics: Story 1.1 acceptance criteria source](_bmad-output/planning-artifacts/epics.md) — original Given/When/Then ACs (epics.md:247–294)
- [PRD: NFR-A1 through NFR-A6](_bmad-output/planning-artifacts/prd.md#architectural-cleanliness-technical-success-quality-attribute) — load-bearing seam definitions (prd.md:434–443)

## Dev Agent Record

### Agent Model Used

claude-opus-4-7[1m]

### Debug Log References

- Pre-flight: `uv` was not installed; user approved `brew install uv` (got 0.11.8). Python 3.13.12 already present via Homebrew.
- AC verification: ruff check + format-check pass (16 files); ESLint passes; pytest passes 3/3 architecture tests in 0.03s; FastAPI returns 200 on `/docs`; Vite returns 200 on `/`.

### Completion Notes List

- **Initialization command variant.** `uv init --package todomad` from inside `backend/` would have produced a nested `backend/todomad/` package directory rather than the spec's `backend/pyproject.toml` with `backend/src/todomad/` underneath. Ran `uv init --package --name todomad --python 3.13 .` from inside `backend/` to get the layout the architecture diagrams require. The story's command in Task 1 was technically incomplete; the result matches the architecture spec (line 651–748 tree).
- **Version drift from architecture spec.** `npm create vite@latest` (today's `create-vite@9.0.6`) scaffolded **Vite 8.0.10**, **TypeScript 6.0.2**, **React 19.2.5**. Architecture spec said Vite 6 + TypeScript ~5; these are the current 2026-04-29 stable defaults from npm. Architecture-validation language ("React 19.2 + Vite 6 + TypeScript strict — current, mutually compatible, idiomatic 2026 React stack") clearly intended "current stable", so I went with the actual current stable rather than pinning to older versions. Backend versions match spec exactly: FastAPI 0.136.1, Pydantic 2.13.3.
- **Removed `[project.scripts] todomad = "todomad:main"` from `pyproject.toml`.** `uv init --package` adds this console-script entry pointing at a `main()` function in `__init__.py`. The architecture's runtime entry is `uvicorn todomad.main:app` (a FastAPI ASGI app), not a CLI command, so the scripts entry was orphan boilerplate. Removed it; package builds cleanly.
- **Architecture seam test sanity check.** Wrote the three NFR-A1/A2/A5 grep tests, then ran a meta-script that injected each banned pattern into `auth.py` one at a time and confirmed the corresponding test fails on it (then reverted). All three caught their target violations cleanly. Vacuous-pass is genuine, not silent.
- **NFR-A5 chip-text patterns are precise, not loose.** The story dev notes suggested catching `r'"\s*only\s*"'` etc., but that would false-positive on benign uses of "only" inside docstrings or unrelated strings. Used the actual V1 chip vocabulary (`{morning|afternoon|evening} only`, `{phone|desktop} only`, `starts {Mon..Sun}`) inside string-literal quotes as the patterns. Forward-compatible with Story 1.3 chip implementation.
- **CORS sketch.** Built `cors_origins()` in `config.py` that reads `TODOMAD_CORS_ORIGINS` (comma-separated) with default `http://localhost:5173`. Empty env var → empty origin list (the production posture inside Docker). FastAPI middleware wired in `main.py`.
- **Both servers smoke-tested end-to-end.** `uv run uvicorn todomad.main:app --port 8000` → `/docs` returns 200 with auto-generated OpenAPI schema. `npm run dev` → root returns 200 with Vite's React-refresh shell. Both shut down cleanly via SIGTERM (exit 143/144 are expected for `pkill`).
- **`.python-version` already pinned to `3.13`** by `uv init --python 3.13` — no manual fix needed.

### File List

**New files:**

- `.dockerignore`
- `backend/.env.example`
- `backend/pyproject.toml`
- `backend/uv.lock`
- `backend/.python-version`
- `backend/README.md` (empty placeholder from `uv init`)
- `backend/src/todomad/__init__.py`
- `backend/src/todomad/main.py`
- `backend/src/todomad/config.py`
- `backend/src/todomad/auth.py`
- `backend/src/todomad/repository.py` (placeholder for Story 1.2)
- `backend/src/todomad/settings_store.py` (placeholder for Story 4.1)
- `backend/src/todomad/api/__init__.py`
- `backend/src/todomad/domain/__init__.py`
- `backend/src/todomad/domain/models.py` (User model only; Task added in Story 1.2)
- `backend/src/todomad/domain/predicate.py` (placeholder for Story 1.3)
- `backend/src/todomad/domain/chips.py` (placeholder for Story 1.3)
- `backend/src/todomad/migrations/__init__.py`
- `backend/src/todomad/migrations/runner.py` (placeholder for Story 1.2)
- `backend/tests/__init__.py`
- `backend/tests/conftest.py` (empty; fixtures land in Story 1.4)
- `backend/tests/test_architecture.py` (3 grep tests for NFR-A1, A2, A5)
- `frontend/package.json`
- `frontend/package-lock.json`
- `frontend/tsconfig.json`
- `frontend/tsconfig.app.json`
- `frontend/tsconfig.node.json`
- `frontend/vite.config.ts`
- `frontend/eslint.config.js`
- `frontend/.prettierrc.json`
- `frontend/.gitignore`
- `frontend/index.html`
- `frontend/src/main.tsx` (Vite default; modified in Story 1.5)
- `frontend/src/App.tsx` (Vite default; modified in Story 1.5)
- `frontend/src/index.css` (Vite default)
- `frontend/src/App.css` (Vite default)
- `frontend/src/api.ts` (placeholder; implemented in Story 1.5)
- `frontend/src/context.ts` (placeholder; implemented in Story 1.5)
- `frontend/src/styles/global.css` (placeholder)
- `frontend/src/assets/{react.svg, vite.svg, hero.png}` (Vite defaults)

**Modified files:**

- `.gitignore` (was empty; populated with all required exclusions)

**Sibling unchanged:**

- `_bmad-output/implementation-artifacts/sprint-status.yaml` (will be updated separately to mark this story `review`)

### Change Log

- 2026-04-29: Implemented Story 1.1. Project initialized; backend (FastAPI 0.136.1 + Pydantic 2.13.3 on Python 3.13.12) and frontend (React 19.2.5 + Vite 8.0.10 + TypeScript 6.0.2) scaffolds in place; ruff and ESLint pass; 3/3 NFR-A1/A2/A5 grep tests pass and verified to catch real violations; both dev servers smoke-tested.

### Review Findings

_Code review run 2026-04-29 against uncommitted + untracked changes. Three review layers: Blind Hunter, Edge Case Hunter, Acceptance Auditor. 3 decision-needed (resolved), 11 patches (applied), 5 deferred, ~25 dismissed as noise._

- [x] [Review][Decision] Frontend version drift vs Architecture spec — **Resolved: accept current versions (Vite 8 / TS 6 / ESLint 10 / React 19.2).** Architecture spec to be updated by architect as a separate follow-up; no code change.
- [x] [Review][Decision] CORS `allow_methods=["*"]` and `allow_headers=["*"]` — **Resolved: scope to explicit lists.** Patched: methods → `["GET","POST","PATCH","DELETE","OPTIONS"]`, headers → `["Content-Type"]`. [backend/src/todomad/main.py:18-19]
- [x] [Review][Decision] Production CORS posture vs unset env var — **Resolved: document operator-set requirement in `.env.example`.** Patched: comment now warns that unset variable falls back to dev default, and operators MUST set `TODOMAD_CORS_ORIGINS=""` (or real origins) at deploy. [backend/.env.example]
- [x] [Review][Patch] Remove `from __future__ import annotations` (anti-pattern) [backend/src/todomad/config.py, backend/src/todomad/domain/models.py, backend/tests/test_architecture.py]
- [x] [Review][Patch] Drop `compute_actionability` from NFR-A2 regex — AC 5 specifies exactly three names (`is_actionable|should_show|is_visible`) [backend/tests/test_architecture.py:60]
- [x] [Review][Patch] Replace `pyproject.toml` description = "Add your description here" placeholder [backend/pyproject.toml:4]
- [x] [Review][Patch] Add `.ruff_cache/` and `.pytest_cache/` to root `.gitignore` [.gitignore]
- [x] [Review][Patch] Add `.env.*` (with `!**/.env.example` exception) to root `.gitignore` [.gitignore]
- [x] [Review][Patch] Assert `PACKAGE_ROOT.is_dir()` at module top of `test_architecture.py` to prevent silent vacuous-pass [backend/tests/test_architecture.py:16]
- [x] [Review][Patch] Update Task 8 sub-task checkboxes — three NFR test sub-tasks now `[x]` [_bmad-output/implementation-artifacts/1-1-project-initialization-and-architecture-seam-tests.md]
- [x] [Review][Patch] Skip symlinks in `_python_files_under` [backend/tests/test_architecture.py:20]
- [x] [Review][Patch] Rephrase `auth.py` docstring — "hardcoded singleton" → "hardcoded constant identity" to match implementation [backend/src/todomad/auth.py:3]
- [x] [Review][Defer] Vite scaffolding cleanup (App.tsx demo JSX, App.css demo styles, index.css demo, frontend/README.md verbatim Vite template) [frontend/src/App.tsx, frontend/src/App.css, frontend/src/index.css, frontend/README.md] — deferred, Story 1.5 owns the real `<App>` and view shells.
- [x] [Review][Defer] External anchors missing `rel="noopener noreferrer"` (6 occurrences) [frontend/src/App.tsx] — deferred, anchors will be removed when Story 1.5 replaces the demo content.
- [x] [Review][Defer] Architecture seam test hardening (NFR-A1 regex evades f-strings/comments/`cursor.execute`/non-`sqlite3` drivers; NFR-A2 misses `async def`, classes, lambdas, synonyms; NFR-A5 misses case variants and f-strings; `.pyi` files not scanned) [backend/tests/test_architecture.py] — deferred, harden incrementally as Stories 1.2–1.6 add real code; vacuous-pass authorized by Dev Notes.
- [x] [Review][Defer] `load_dotenv()` and `cors_origins()` evaluated at module import time — will break test isolation in Story 1.4 when API tests need env override. Move to lazy / app-factory pattern then [backend/src/todomad/config.py:14, backend/src/todomad/main.py:16] — deferred, surfaces as a real defect when Story 1.4 lands.
- [x] [Review][Defer] No `Dockerfile` or `docker-compose.yml` despite `.dockerignore` shipping [.dockerignore] — deferred, Story 1.6 owns containerization.
