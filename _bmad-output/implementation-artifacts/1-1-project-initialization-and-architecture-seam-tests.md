# Story 1.1: Project Initialization & Architecture Seam Tests

Status: ready-for-dev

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

- [ ] **Task 1: Initialize backend project with `uv`** (AC: 1)
  - [ ] From project root, create `backend/` directory
  - [ ] Inside `backend/`, run `uv init --package todomad`
  - [ ] Verify `backend/pyproject.toml` and `backend/.python-version` are created; if `.python-version` says anything other than `3.13`, overwrite to `3.13`
  - [ ] Run `uv add fastapi 'uvicorn[standard]' pydantic python-dotenv`
  - [ ] Run `uv add --dev pytest ruff httpx`
  - [ ] Verify `backend/uv.lock` exists and has all six dependencies tracked

- [ ] **Task 2: Initialize frontend project with Vite** (AC: 1)
  - [ ] From project root, run `npm create vite@latest frontend -- --template react-ts`
  - [ ] `cd frontend && npm install`
  - [ ] Run `npm install react-router` (React Router v7, declarative mode — confirmed by Architecture)
  - [ ] Run `npm install --save-dev vitest @testing-library/react @testing-library/jest-dom prettier`
  - [ ] Verify `frontend/package.json` has all dependencies and `frontend/package-lock.json` exists

- [ ] **Task 3: Scaffold backend source tree** (AC: 2)
  - [ ] Create directories: `backend/src/todomad/api/`, `backend/src/todomad/domain/`, `backend/src/todomad/migrations/`
  - [ ] Create empty `__init__.py` files in `backend/src/todomad/`, `api/`, `domain/`, `migrations/`
  - [ ] Create placeholder modules with single-line stubs (e.g., a comment + a `pass` or empty class) for: `main.py`, `config.py`, `repository.py`, `settings_store.py`, `domain/predicate.py`, `domain/chips.py`, `migrations/runner.py`
  - [ ] `models.py` and `auth.py` will be implemented in Task 5 — leave as empty placeholders for now if not implementing immediately

- [ ] **Task 4: Scaffold frontend source tree** (AC: 2)
  - [ ] Create directories: `frontend/src/views/`, `frontend/src/components/`, `frontend/src/styles/`
  - [ ] Create `frontend/src/styles/global.css` (empty or with a single CSS reset rule)
  - [ ] Create `frontend/src/api.ts` and `frontend/src/context.ts` as empty placeholder modules with a single `export {}` line so TypeScript doesn't complain
  - [ ] Vite's default `main.tsx` and `App.tsx` are kept (they will be modified in Story 1.5)

- [ ] **Task 5: Implement `current_user()` and the `User` model** (AC: 3)
  - [ ] In `backend/src/todomad/domain/models.py`, define a Pydantic v2 `User` model with `model_config = ConfigDict(strict=True)`, fields `id: int` and `name: str`
  - [ ] In `backend/src/todomad/auth.py`, import `User` from `domain.models` and define `def current_user() -> User: return User(id=1, name="self")`
  - [ ] No other module should read user identity — verifiable later via NFR-A3 enforcement (manual code review for V1; full grep test ships in a later story when more code exists)

- [ ] **Task 6: Configure ruff (backend linting)** (AC: 4)
  - [ ] Add a `[tool.ruff]` section to `backend/pyproject.toml` (or create `backend/ruff.toml`) configured for Python 3.13, line length 100, and select rule sets `E`, `F`, `W`, `I`, `UP`, `B` (Pyflakes, pycodestyle, isort, pyupgrade, bugbear) — replaces black + isort + flake8 + pyupgrade per Architecture
  - [ ] Run `uv run ruff format .` once to baseline formatting
  - [ ] Verify `uv run ruff check .` and `uv run ruff format --check .` both exit 0

- [ ] **Task 7: Configure ESLint and Prettier (frontend linting)** (AC: 4)
  - [ ] Confirm `frontend/eslint.config.js` (Vite's default flat config) exists; if it doesn't, install `@eslint/js`, `typescript-eslint`, `eslint-plugin-react-hooks`, `eslint-plugin-react-refresh` and create one
  - [ ] Add an `npm run lint` script to `frontend/package.json` if not present: `"lint": "eslint ."`
  - [ ] Add `frontend/.prettierrc` with project formatting preferences (or omit and rely on defaults)
  - [ ] Verify `npm run lint` exits 0

- [ ] **Task 8: Implement architecture seam tests** (AC: 5)
  - [ ] Create `backend/tests/__init__.py` and `backend/tests/conftest.py` (empty conftest is fine for now)
  - [ ] Create `backend/tests/test_architecture.py` with three pytest functions:
    - [ ] `test_nfr_a1_no_sql_outside_repository`: walks all `.py` files under `backend/src/todomad/` excluding `repository.py` and `migrations/`, asserts none contain `import sqlite3` or SQL keyword regex (`r'\b(SELECT|INSERT INTO|UPDATE |DELETE FROM|CREATE TABLE)\b'`)
    - [ ] `test_nfr_a2_no_actionability_logic_outside_predicate`: walks all `.py` files under `backend/src/todomad/` excluding `domain/predicate.py`, asserts none define functions matching `r'def\s+(is_actionable|should_show|is_visible)'`
    - [ ] `test_nfr_a5_no_chip_text_outside_chips`: walks all `.py` files under `backend/src/todomad/` excluding `domain/chips.py` and tests, asserts none contain forbidden chip-text patterns (`r'"\s*only\s*"'`, `r'"starts\s'`, etc.) — be precise with regex to avoid false positives on substrings
  - [ ] Run `uv run pytest backend/tests/test_architecture.py` and confirm all three pass (vacuously)

- [ ] **Task 9: Wire minimal FastAPI app** (AC: 6)
  - [ ] In `backend/src/todomad/main.py`, create a FastAPI instance: `app = FastAPI(title="todomad")`
  - [ ] Add CORS middleware reading allowed origins from env var `TODOMAD_CORS_ORIGINS` (comma-separated, default `http://localhost:5173` for dev) — implementation can live in `main.py` or `config.py`
  - [ ] No routes yet — `/docs` is auto-generated by FastAPI and is sufficient for AC 6
  - [ ] Run `uv run uvicorn todomad.main:app --reload --port 8000` and verify `curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/docs` returns `200`

- [ ] **Task 10: Verify Vite dev server** (AC: 7)
  - [ ] From `frontend/`, run `npm run dev`
  - [ ] Visit `http://localhost:5173/` in a browser; the default Vite + React page should load
  - [ ] Stop the server

- [ ] **Task 11: Create root config files** (AC: 8)
  - [ ] Create `.gitignore` at project root with entries: `data/`, `.env`, `node_modules/`, `dist/`, `__pycache__/`, `.venv/`, `*.db`, `*.pyc`, `.DS_Store`, `*.log`
  - [ ] Create `.dockerignore` at project root with entries: `node_modules/`, `.venv/`, `data/`, `tests/`, `.git/`, `**/__pycache__/`, `*.log`, `.env`
  - [ ] Create `backend/.env.example` documenting all three env vars with example values:
    ```
    TODOMAD_DB_PATH=./data/todomad.db
    TODOMAD_SETTINGS_PATH=./data/settings.json
    TODOMAD_CORS_ORIGINS=http://localhost:5173
    ```
  - [ ] Verify `backend/.python-version` contains `3.13` (overwrite if `uv init` produced something else)

- [ ] **Task 12: Final verification — run every AC command** (AC: all)
  - [ ] `cd backend && uv run ruff check .` → exit 0
  - [ ] `cd backend && uv run ruff format --check .` → exit 0
  - [ ] `cd backend && uv run pytest backend/tests/test_architecture.py` → exit 0, 3 tests pass
  - [ ] `cd frontend && npm run lint` → exit 0
  - [ ] FastAPI server: `curl http://localhost:8000/docs` → 200
  - [ ] Vite server: `http://localhost:5173/` loads default page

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

### Completion Notes List

### File List
