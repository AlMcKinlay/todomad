---
stepsCompleted:
  - step-01-init
  - step-02-context
  - step-03-starter
  - step-04-decisions
  - step-05-patterns
  - step-06-structure
  - step-07-validation
  - step-08-complete
inputDocuments:
  - _bmad-output/planning-artifacts/prd.md
  - _bmad-output/planning-artifacts/product-brief-todomad.md
  - _bmad-output/planning-artifacts/product-brief-todomad-distillate.md
workflowType: 'architecture'
lastStep: 8
status: 'complete'
project_name: 'todomad'
user_name: 'Al'
date: '2026-04-29'
completedAt: '2026-04-29'
---

# Architecture Decision Document

_This document builds collaboratively through step-by-step discovery. Sections are appended as we work through each architectural decision together._

## Project Context Analysis

### Requirements Overview

**Functional Requirements:** 37 FRs organized into seven capability areas:

- **Task Management (FR1–FR9):** CRUD on tasks; three optional context fields (`start_date`, `time_window`, `device`); incomplete tasks persist indefinitely with no auto-archive or rollover.
- **Predicate Evaluation (FR10–FR15):** Single canonical `is_actionable(task, now, device) -> bool`; logical AND across three conditions; "no constraint" semantics for unset fields; inclusive-start, exclusive-end intervals; client-supplied `now` and `device`; hard-coded V1 windows (morning 06:00–12:00, afternoon 12:00–18:00, evening 18:00–23:00).
- **Now View (FR16–FR20):** Default surface; predicate-filtered at page-load; honest empty state (no fallback to "all tasks"); page-load-only re-evaluation (no live updates).
- **Upcoming View (FR21–FR27):** All tasks visible, day-grouped, infinite scroll; reason chip on every hidden row; precedence-based first-failing chip selection; no chipless suppression.
- **Time & Device Context (FR28–FR31):** Browser-local-time as authoritative `now`; UA + viewport device detection; manual device override (Growth); custom device label (Growth).
- **Demo Affordance (FR32–FR34):** Simulated `now` and device controls (Growth, MVP-adjacent); always-present-but-collapsed UI.
- **Data Persistence & Export (FR35–FR37):** Tasks and settings persist across sessions; one-click JSON export (Growth).

**Non-Functional Requirements:** 18 NFRs across five categories, with the architectural-cleanliness set (NFR-A1–A6) acting as the project's load-bearing technical-success criteria:

- **Performance (P1–P4):** Perceptive bar only — task capture instantaneous, Now first-paint <500ms for hundreds of tasks, predicate evaluation negligible <10k tasks, no concurrent-user requirements.
- **Security & Privacy (S1–S5):** Stated V1 posture is "anyone with network access reads/writes"; loopback or private network only; no PII telemetry; SQLite plaintext on disk.
- **Reliability (R1–R4):** Single SQLite source of truth, no backups by design (JSON export is the only data-portability tool), transactional writes, last-write-wins on rare conflicts.
- **Architectural Cleanliness (A1–A6):** All SQL routes through one repository module; predicate exists as single named function; `current_user()` used everywhere user-scope will eventually matter; FE↔BE contract is JSON over HTTP only; chip vocabulary lives in one shared constant; API design is additive (no breaking renames). Each is grep-testable or extension-testable; together they are Journey 4's acceptance criteria.
- **Accessibility (X1–X3):** Semantic HTML hygiene only; no formal WCAG tier; deferred to V2+.

### Scale & Complexity

- **Primary domain:** Web application (browser FE + JSON API + SQLite BE)
- **Complexity level:** Low domain complexity, medium specification complexity (predicate semantics exhaustively pinned)
- **Project context:** Greenfield, single-user, self-hosted
- **Estimated V1 architectural components:** ~6–7 — web frontend, JSON API / route layer, predicate (domain) layer, repository module, SQLite database, `current_user()` helper, settings module
- **Hard timebox:** ~8 working hours, single developer — dominant non-technical constraint; pre-committed drop-if-tight fallbacks exist for Should-tier features

### Technical Constraints & Dependencies

**Pinned by PRD/brief (non-negotiable):**

- Browser-local-time as authoritative clock; server never asks "what time is it"
- Page-load refresh model only — no websockets, no polling, no live clock-tick re-render
- JSON over HTTP as the sole FE↔BE contract; no shared models, no SSR-coupled HTML, no GraphQL, no RPC
- SQLite for V1, with repository-layer seam to enable Postgres swap as a single-file change
- `current_user()` helper in place from V1 even though it returns a singleton, to keep V2 auth additive
- No formal accessibility tier, no SEO, no public-hosting hardening for V1
- Latest stable Chrome / Firefox / Safari only — no IE, no legacy browser matrix

**Open questions to resolve in this workflow (called out in PRD/brief):**

- Frontend architecture style — SPA vs MPA — explicit architect's call (PRD §"Architecture style")
- Settings persistence — same SQLite DB as tasks, or separate config file?
- SQLite file location on disk — project root? `~/.todomad/`? Env-var configurable?
- JSON export format — flat task array, or structured with metadata + schema version?
- Reason chip authoring locus — BE computes chip text, or BE returns reason code and FE composes from shared vocabulary constant?

### Cross-Cutting Concerns Identified

- **The predicate cuts across every layer.** Schema (3 context fields), API request payload (`now`, `device`), API response shape (`is_actionable` flag + reason chip on every task), FE rendering (Now-filter + Upcoming-chips), and tests (7 acceptance scenarios become test cases verbatim).
- **Reason chip vocabulary** is a shared concept between BE (which knows *why* a task is hidden) and FE (which renders the chip). Architecture must decide whether vocabulary lives in BE, FE, or a shared constant module — but NFR-A5 forbids string literals in view code.
- **`current_user()`** is invoked by every operation that will eventually be user-scoped — task CRUD, settings CRUD, list endpoint. Naming and call-site discipline matter even though V1 returns a singleton.
- **Single list endpoint, dual-view consumer.** The list response must carry per-task actionability + reason data so Now and Upcoming can both render from one round-trip — a load-bearing API-shape constraint, not a "nice to have."
- **Time-window vocabulary** is hard-coded for V1 (FR15) but architecture should not bake the constants into so many places that V2 user-configurable windows become a refactor.
- **Anti-features as architectural constraints.** AI scheduling, notifications, multi-user, live updates are explicitly rejected — architecture must not leave half-built hooks for them.

## Starter Template Evaluation

### Primary Technology Domain

Web application — Python backend (FastAPI) + React frontend (Vite + TypeScript) + SQLite + Docker.

### Starter Options Considered

A focused web search confirmed there is no widely-maintained, opinion-aligned "FastAPI + Vite React + SQLite + Docker" CLI starter as of 2026. Available cookiecutter / generator options were either heavy on framework conventions that fight the architectural seams (e.g., bundled SQLAlchemy + Alembic, multi-service docker-compose, BFF patterns), unmaintained, or opinionated about choices V1 doesn't need to make (auth, multi-tenancy, observability stacks).

The recommended path is therefore **scaffolding from official tools** — `uv init` for backend, `npm create vite@latest --template react-ts` for frontend — and laying out the project structure to fit the seam requirements (NFR-A1–A6). This trades a few minutes of structural setup for a clean fit with the architectural acceptance criteria and avoids inheriting decisions that would later need to be undone.

### Selected Starter: Hand-scaffolded from `uv init` + `npm create vite@latest`

**Rationale for Selection:**

- Fits the eight-hour timebox (initialization is minutes, not hours)
- Best-practice idiomatic Python (uv + FastAPI + Pydantic + ruff + pytest) supports the stated learning goal
- Project structure can be designed around the named architectural seams rather than retrofitted
- Zero unmaintained dependencies inherited
- React 19 + Vite + TypeScript is the canonical 2026 React starting point

**Initialization Commands:**

```bash
# Backend
mkdir backend && cd backend
uv init --package todomad
uv add fastapi 'uvicorn[standard]' pydantic
uv add --dev pytest ruff httpx

# Frontend (from project root)
npm create vite@latest frontend -- --template react-ts
cd frontend && npm install
```

### Architectural Decisions Provided by Starter

**Language & Runtime:**

- Backend: Python 3.13 with full type-hint usage (Pydantic-validated at runtime via FastAPI)
- Frontend: TypeScript (strict mode), React 19.2, Node.js 20.19+ / 22.12+
- Single-container Docker deployment (multi-stage build: Node for FE build, Python slim for runtime)

**Data Layer:**

- SQLite via Python stdlib `sqlite3` — *not SQLAlchemy*. Repository module is the abstraction (NFR-A1); adding an ORM in V1 doubles the learning surface for no V1 win. SQLAlchemy is a known additive change if V2 brings Postgres or complex queries.
- Single SQLite file, location configurable via env var (resolves brief open question)

**Web Framework:**

- FastAPI for routes + Pydantic for request/response models
- OpenAPI schema auto-generated (free durable artifact for the JSON API contract)
- StaticFiles mount serves the built FE bundle from the same FastAPI app, single port

**Build Tooling:**

- Backend: `uv` for dependency management + venv (modern Python standard, replaces pip/pip-tools/poetry/pyenv)
- Frontend: Vite 6 (dev server + production bundler), Vitest (test runner, Vite-native)

**Testing Framework:**

- Backend: pytest + httpx for FastAPI integration tests
- Frontend: Vitest + React Testing Library
- The 7 brief acceptance scenarios become predicate unit tests verbatim (per PRD risk mitigation)

**Linting & Formatting:**

- Backend: ruff (single tool replacing black + isort + flake8 + pyupgrade)
- Frontend: ESLint + Prettier (Vite default config)

**Code Organization:**

```
todomad/
├── backend/
│   ├── pyproject.toml, uv.lock
│   └── src/todomad/
│       ├── main.py             # FastAPI app, route + static mount
│       ├── api/                # route handlers (per-resource files)
│       ├── domain/
│       │   ├── predicate.py    # is_actionable() — NFR-A2
│       │   ├── chips.py        # reason chip vocabulary — NFR-A5
│       │   └── models.py       # Pydantic request/response shapes
│       ├── repository.py       # all SQL lives here — NFR-A1
│       └── auth.py             # current_user() — NFR-A3
│   └── tests/
├── frontend/
│   ├── package.json, tsconfig.json, vite.config.ts
│   └── src/
│       ├── main.tsx, App.tsx
│       ├── api.ts              # typed JSON API client
│       └── views/
│           ├── NowView.tsx
│           └── UpcomingView.tsx
│   └── tests/
├── Dockerfile                  # multi-stage: Node build → Python slim runtime
├── docker-compose.yml          # local convenience, mounts SQLite file
└── README.md
```

**Development Experience:**

- Vite dev server with HMR for FE
- `uvicorn --reload` for BE hot reload during dev
- `docker compose up` for one-command production-like local run
- ruff format + ruff check + ESLint pre-commit hooks (optional, story-1 decision)

**Architectural call forced by stack split (FE Python ≠ BE TypeScript):**

Reason chip text is computed BE-side and shipped in the API response (`{ "is_actionable": false, "reason_chip": "evening only" }`). FE renders the string verbatim and contains no chip-text literals — satisfies NFR-A5 cleanly across language boundary. Future frontends (CLI, Raycast) inherit chip text for free.

**Note:** Project initialization using these commands should be the first implementation story.

## Core Architectural Decisions

### Decision Priority Analysis

**Critical (block implementation):** schema design, repository shape, API endpoint surface, request/response payload shape (especially how `now` and `device` flow), Docker layout, settings storage path.

**Important (shape architecture):** chip-text computation locus (BE-side), migration approach, routing approach, env-var contract.

**Deferred (post-V1):** auth pattern (V2-gated), HTTPS posture (V2-gated), structured logging, rate limiting, monitoring, health-check endpoint.

### Data Architecture

**Storage:** SQLite via Python stdlib `sqlite3`. Single file, location configurable via `TODOMAD_DB_PATH` (default `/data/todomad.db` in container, `./data/todomad.db` for local dev).

**Schema (V1):**

```sql
-- Schema version is tracked via SQLite's built-in PRAGMA user_version,
-- not a dedicated table. The migration runner reads/writes it directly.

CREATE TABLE IF NOT EXISTS tasks (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id     INTEGER NOT NULL DEFAULT 1,         -- forward-ready for V2 auth
  title       TEXT NOT NULL,
  start_date  TEXT,                               -- ISO 8601 'YYYY-MM-DD' or NULL
  time_window TEXT,                               -- 'morning' | 'afternoon' | 'evening' | NULL
  device      TEXT NOT NULL DEFAULT 'any',        -- 'phone' | 'desktop' | 'any'
  completed   INTEGER NOT NULL DEFAULT 0,
  created_at  TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_tasks_user ON tasks(user_id);
```

**Settings storage:** JSON config file (separate from SQLite). Path configurable via `TODOMAD_SETTINGS_PATH` (default `/data/settings.json` in container, `./data/settings.json` local). Shape:

```json
{
  "device_override": null,
  "device_label":    null
}
```

A `backend/src/todomad/settings.py` module owns reads/writes with atomic write (temp-file + rename) to prevent torn writes. Settings are keyed implicitly to V1's singleton user; V2 multi-user moves settings into the DB or splits to per-user files — a known additive change.

**Validation strategy:** Pydantic v2 models at the API boundary AND as the canonical task representation throughout the BE. Repository accepts/returns `Task` Pydantic models — no parallel "DB row" dataclasses. Single source of truth for the task shape; FastAPI gets free request validation + OpenAPI schema generation.

**ID strategy:** integer autoincrement primary key. Sufficient for single-user; UUIDs add no V1 value.

**Migrations:** Hand-rolled SQL migration files in `backend/src/todomad/migrations/`, named `0001_initial.sql`, `0002_*.sql`, etc. A `migrations.py` module checks SQLite's `PRAGMA user_version`, applies any unapplied scripts in order at app startup, increments `user_version`. The right scope for SQLAlchemy-less Python at V1 size; **Alembic** is the natural successor *if* V2 introduces SQLAlchemy.

**Caching:** none. NFR-P3 makes it unnecessary at V1 scale.

### Authentication & Security

- **Authentication:** none in V1. `backend/src/todomad/auth.py` exports `current_user() -> User`, returning a hardcoded `User(id=1, name="self")`. Every repository call filters on `current_user().id` (NFR-A3 discipline).
- **Authorization:** N/A (single-user).
- **Security middleware:** FastAPI `CORSMiddleware` permitting origins from `TODOMAD_CORS_ORIGINS` (env var; default `http://localhost:5173` for dev; empty in production since FE and BE share an origin inside the Docker container).
- **Encryption:** none. SQLite + JSON config plaintext on disk (NFR-S4).
- **API security:** none. Open access on the loopback URL is the explicit V1 posture (NFR-S1, NFR-S2).
- **HTTPS:** out of V1 scope. Reverse proxy (Caddy/nginx) is the path if V2 ever lands behind public DNS; gated on V2 auth.
- **Telemetry:** none (NFR-S5).

### API & Communication Patterns

**Style:** REST over JSON, no URL versioning, OpenAPI auto-generated by FastAPI at `/docs`.

**Endpoint surface:**

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/tasks?now={iso8601}&device={phone\|desktop}` | List all tasks; per-task `is_actionable` + `reason_chip` |
| `POST` | `/api/tasks` | Create task (FR1) |
| `PATCH` | `/api/tasks/{id}` | Edit any field, including `completed: bool` for complete/revert (FR2, FR3) |
| `DELETE` | `/api/tasks/{id}` | Delete task (FR4) |
| `GET` | `/api/settings` | Get settings |
| `PUT` | `/api/settings` | Replace settings |
| `GET` | `/api/export` | Full JSON dump of all tasks (FR37) |

**Request payload for `GET /api/tasks`:** `now` (ISO 8601 datetime — browser-local-time per FR28) and `device` (`phone` or `desktop` per FR29) as **required query parameters**. Server never invents these values (FR14).

**Response shape for `GET /api/tasks`:** array of task objects, each carrying `is_actionable: bool` and (when false) `reason_chip: string`. One round-trip, both views renderable from the response. Chip text is BE-computed (NFR-A5).

**Error shape:** FastAPI default — `{"detail": "human message"}` with conventional HTTP status codes. No custom error codes in V1.

**Versioning policy:** none. NFR-A6 mandates additive evolution. Future breaking changes mount at `/api/v2/`.

**Rate limiting:** none (single-user, loopback).

### Frontend Architecture

- **Framework:** React 19.2 + TypeScript (strict) + Vite 6.
- **Routing:** React Router v7 in declarative mode. Routes: `/` → `NowView`, `/upcoming` → `UpcomingView`. Browser back/forward works; FR21 (navigate Now ↔ Upcoming without losing scroll) is easier with a real router preserving component state.
- **State management:** React built-in hooks only. Top-level `useState` for tasks, `useReducer` for settings. No Redux / Zustand / Jotai / TanStack Query.
- **Data fetching:** `fetch()` calls in a typed `src/api.ts` module. Re-fetch on view mount + after every mutation (page-load refresh model, FR20). No client-side cache layer.
- **Browser-local-time + device detection:** lives in `src/context.ts` (UA + viewport rules + settings override consulted), and is passed in every API request. Single source.
- **Component organization:**
  - `src/views/{NowView,UpcomingView}.tsx` — top-level view components
  - `src/components/` — leaf UI (`TaskRow`, `ReasonChip`, `DemoControls`, etc.)
  - `src/api.ts` — typed JSON API client + types
  - `src/context.ts` — `now` / device computation
  - `src/main.tsx` + `App.tsx` — router setup, layout shell
- **Styling:** vanilla CSS / CSS Modules. No Tailwind, no styled-components.
- **Forms:** plain controlled inputs + `onSubmit`. No React Hook Form / Formik (overkill for the surface area).
- **Tests:** Vitest + React Testing Library.
- **Performance optimization:** none active. Vite + React 19 default build satisfies NFR-P2.

### Infrastructure & Deployment

- **Container:** multi-stage Dockerfile.
  - Stage 1 (`node:22-alpine`): `npm ci && npm run build` → produces `frontend/dist/`.
  - Stage 2 (`python:3.13-slim`): `uv sync --frozen`, copy `backend/src/`, copy built `frontend/dist/`, `CMD ["uvicorn", "todomad.main:app", "--host", "0.0.0.0", "--port", "8000"]`.
- **`docker-compose.yml`:** local-run convenience; mounts `./data/` so `todomad.db` + `settings.json` persist across container restarts.
- **Configuration:** env vars only — three of them.
  - `TODOMAD_DB_PATH` — SQLite file location
  - `TODOMAD_SETTINGS_PATH` — JSON settings file location
  - `TODOMAD_CORS_ORIGINS` — comma-separated allowed origins (empty for prod)
- **Local dev ergonomics:** `python-dotenv` loads `backend/.env` if present (gitignored). Container reads env vars directly.
- **CI/CD:** none in V1. Build = `docker build -t todomad .`; deploy = `docker run -v ./data:/data -p 8000:8000 todomad`.
- **Logging:** Python stdlib `logging` → stdout. No structured-log formatter, no log shipper.
- **Monitoring:** none. Optional V2 addition: `/healthz` endpoint.
- **Backups:** user's responsibility (NFR-R1, R2). The `./data/` directory is the backup boundary — copying it backs up everything (DB + settings).

### Decision Impact Analysis

**Implementation sequence:**

1. Project initialization (per Starter Template section): `uv init` + `npm create vite`, scaffold directory structure, lock dependencies.
2. Schema + migration runner + repository module — the foundation. Repository fully covers task CRUD before any API route is wired.
3. `is_actionable()` predicate + chip vocabulary — the heart of the product. **Write the 7 brief acceptance scenarios as pytest tests FIRST**, then implement until green (per PRD risk mitigation).
4. API routes — tasks CRUD + list endpoint with predicate-driven response shape.
5. FE: API client (`api.ts`), context module (`now` + device), Now view rendering.
6. FE: Upcoming view + reason chip rendering + React Router wiring.
7. Settings module + device override + demo controls (FR32–34).
8. JSON export endpoint + FE button (FR37, Growth).
9. Dockerfile + docker-compose + smoke-test the container end-to-end.

**Cross-component dependencies:**

- Predicate + chip vocabulary are upstream of everything visible — must be written and tested before API or FE work begins.
- Repository must precede any route handler; only `repository.py` may import `sqlite3` (NFR-A1).
- `current_user()` must precede any repository method call; downstream code never touches user identity directly (NFR-A3).
- API request shape (`now`, `device` query params) locks FE↔BE contract — both sides depend on it before they can diverge.
- Reason chip text shipped from BE → FE must use stable strings; chip vocabulary changes are BE-side only (NFR-A5).
- Docker `./data/` volume mount must align with `TODOMAD_DB_PATH` and `TODOMAD_SETTINGS_PATH` defaults — single config truth.

## Implementation Patterns & Consistency Rules

### Pattern Categories Defined

This section pins conventions that downstream AI agents (or future contributors) might otherwise pick differently. Rules cover naming, structure, format, communication, and process. Where the stack choice already implies an idiom (PEP 8 for Python, React conventions for TypeScript), this section reinforces rather than redefines.

### Naming Patterns

**Database naming:**

- Tables: `snake_case`, **plural** noun (`tasks`, `schema_version`)
- Columns: `snake_case` (`user_id`, `start_date`, `time_window`, `created_at`)
- Primary key: always `id` (integer autoincrement)
- Foreign keys: `<table>_id` (e.g., `user_id`)
- Indexes: `idx_<table>_<column>` (e.g., `idx_tasks_user`)
- Booleans stored as `INTEGER` (0/1); conversion to/from `bool` happens in `repository.py` only

**API naming:**

- Endpoint paths: lowercase, plural noun, kebab-case if multi-word (`/api/tasks`, `/api/settings`)
- Path parameters: FastAPI `{id}` brace style (`/api/tasks/{id}`)
- Query parameters: `snake_case` (`?now=...&device=...`)
- HTTP methods: standard REST semantics (`GET` list/read, `POST` create, `PATCH` partial update, `PUT` full replace, `DELETE`)
- No URL versioning in V1 (`/api/...` not `/api/v1/...`)
- Action endpoints (rare): `/api/tasks/{id}/<action>` (e.g., `/complete`)

**JSON field naming:** snake_case in both directions. Python's natural casing is the wire format. TypeScript types in `frontend/src/api.ts` accept snake_case keys without conversion. No camelcase-keys / humps libraries.

**Python code naming (PEP 8):**

- Modules / files: `snake_case.py` (`predicate.py`, `repository.py`, `auth.py`)
- Functions / variables: `snake_case` (`is_actionable`, `current_user`, `task_id`)
- Classes (incl. Pydantic models): `PascalCase` (`Task`, `Settings`, `User`)
- Constants: `UPPER_SNAKE_CASE` (`TIME_WINDOWS`, `CHIP_TEMPLATES`)
- Type aliases: `PascalCase`

**TypeScript code naming:**

- Component files: `PascalCase.tsx` (`NowView.tsx`, `TaskRow.tsx`, `ReasonChip.tsx`)
- Non-component files: `camelCase.ts` (`api.ts`, `context.ts`)
- Functions / variables: `camelCase` (`fetchTasks`, `handleSubmit`)
- Components / types / interfaces: `PascalCase` (`Task`, `NowView`, `ApiClient`)
- Constants: `UPPER_SNAKE_CASE` for module-scoped constants; `camelCase` for inline literals
- React hooks: `useFooBar` prefix (React convention)

**Migration files:** `backend/src/todomad/migrations/<NNNN>_<short_name>.sql` with zero-padded 4-digit numbers (`0001_initial.sql`, `0002_add_priority.sql`).

### Structure Patterns

**Backend project structure:**

```
backend/
├── pyproject.toml
├── uv.lock
├── .env (gitignored)
├── src/todomad/
│   ├── __init__.py
│   ├── main.py             # FastAPI app + StaticFiles mount
│   ├── api/                # one file per resource
│   │   ├── __init__.py
│   │   ├── tasks.py
│   │   ├── settings.py
│   │   └── export.py
│   ├── domain/
│   │   ├── __init__.py
│   │   ├── models.py       # Pydantic models (Task, Settings, User, etc.)
│   │   ├── predicate.py    # is_actionable() — NFR-A2 home
│   │   └── chips.py        # chip vocabulary constants — NFR-A5 home
│   ├── repository.py       # ALL sqlite3 imports + queries — NFR-A1 home
│   ├── auth.py             # current_user() — NFR-A3 home
│   ├── settings.py         # JSON settings file I/O
│   └── migrations/
│       ├── runner.py
│       └── 0001_initial.sql
└── tests/
    ├── conftest.py
    ├── test_predicate.py    # 7 brief acceptance scenarios live here
    ├── test_repository.py
    ├── test_api_tasks.py
    └── test_api_settings.py
```

**Frontend project structure:**

```
frontend/
├── package.json
├── tsconfig.json
├── vite.config.ts
├── index.html
└── src/
    ├── main.tsx            # React root + Router setup
    ├── App.tsx             # layout shell, route definitions
    ├── api.ts              # typed JSON API client + types
    ├── context.ts          # now / device computation
    ├── views/
    │   ├── NowView.tsx
    │   └── UpcomingView.tsx
    ├── components/
    │   ├── TaskRow.tsx
    │   ├── ReasonChip.tsx
    │   ├── DemoControls.tsx
    │   └── *.test.tsx       # co-located tests
    └── styles/
        └── global.css
```

**Test location:**

- **Backend:** dedicated `backend/tests/` directory, mirrors `src/todomad/` structure. Files prefixed `test_`. pytest auto-discovers.
- **Frontend:** co-located `*.test.tsx` next to the file under test. Vitest auto-discovers.

**Configuration files:**

- Root: `Dockerfile`, `docker-compose.yml`, `.gitignore`, `README.md`
- Backend env: `backend/.env` (local only, gitignored); `.env.example` checked in
- No frontend env vars for V1

**Static asset organization:** `frontend/src/assets/` for any images/icons. No CDN, all bundled by Vite.

### Format Patterns

**API response shapes:**

- **No envelope.** Return resources directly. List: `[{...}, {...}]`. Single: `{...}`. Empty list: `[]`.
- **Errors use FastAPI default:** `{"detail": "human-readable message"}` with conventional HTTP status codes (`400` validation, `404` not found, `409` conflict, `500` server error).
- 204 No Content for `DELETE` success; 200 with body for `PATCH`/`POST`.

**Date / datetime format:**

- Dates: ISO 8601 `YYYY-MM-DD` strings (e.g., `"2026-04-29"`). No timezones.
- Datetimes (the `now` query param + any audit fields): ISO 8601 `YYYY-MM-DDTHH:mm:ss` strings **without** `Z` suffix and **without** offset — they represent browser-local time per FR28. *This is intentional and against typical "always UTC on the wire" practice.* Server treats `now` as a wall-clock value, never converts.
- `created_at` / `updated_at` columns store SQLite `datetime('now')` UTC server-time; these are operational metadata, not predicate input.

**Booleans:**

- JSON: `true` / `false`
- SQLite: `INTEGER` (0/1); conversion in repository only
- Python: `bool`
- TypeScript: `boolean`

**Null handling:**

- Unset fields are JSON `null`, never `""` empty string, never missing key.
- Pydantic models declare optional fields with `Optional[T]` / `T | None` and default `None`.
- TypeScript types use `T | null`, not `T?` (avoid `undefined`/`null` ambiguity at the API boundary).

**Pydantic configuration (BE):** strict mode, no implicit type coercion of strings to ints. `model_config = ConfigDict(strict=True)` on all API-boundary models.

### Communication Patterns

**No event system in V1.** Data flow is FE-pull → BE-respond. No domain events, no pub/sub, no message queue.

**State updates (FE):**

- Always immutable. `setTasks([...tasks, newTask])`, never `tasks.push(newTask)`.
- After every mutation: re-fetch the affected resource list (page-load refresh model — no client-side cache reconciliation).

**FE → BE request pattern:**

1. Component effect fires (mount or user action).
2. `api.ts` builds request: pulls `now` from `context.ts`, pulls `device` from `context.ts` (which consults settings override + UA + viewport).
3. `fetch()` call; success returns typed response.
4. Component updates local state with response.
5. On mutation, refetch list → update state.

**Logging:**

- **BE:** Python `logging` module. Level `INFO` default, override via `TODOMAD_LOG_LEVEL` env var. Logger name = module name (`logging.getLogger(__name__)`). Plain text format, stdout. No JSON formatter in V1.
- **FE:** `console.log` / `console.warn` / `console.error` for development debugging only. No log shipper, no telemetry (NFR-S5).

### Process Patterns

**Error handling (BE):**

- Pydantic validation errors → automatic 422 by FastAPI.
- Domain errors (e.g., task not found) → raise `HTTPException(status_code=404, detail="...")` from route handler.
- Unexpected exceptions → FastAPI default 500 + log full traceback at `ERROR` level.
- Repository methods do not catch DB exceptions; they propagate. Routes translate to HTTP errors.

**Error handling (FE):**

- One global `<ErrorBoundary>` wrapping `<App>` for render-tree exceptions.
- API client (`api.ts`) throws on non-2xx; calling components handle in `try/catch` and surface a human message via inline error UI (banner or inline message, not modal).
- No retry logic in V1 (single-user, loopback — failures are usually immediately fixable).

**Loading states:**

- Per-view, local. `const [loading, setLoading] = useState(true)`.
- No global loading indicator.
- "Empty" and "loading" are visually distinct states.

**Validation timing:**

- BE: at API boundary, automatic via Pydantic. Repository assumes valid inputs.
- FE: light pre-submit validation (required fields, parseable date). BE remains the source of truth — never trust FE validation alone.

**Authentication flow:** N/A in V1 (NFR-S1).

### Enforcement Guidelines

**All AI agents MUST:**

- Place all `import sqlite3` and SQL string literals in `backend/src/todomad/repository.py` only. (NFR-A1; grep-testable.)
- Place all visibility/actionability logic inside `is_actionable(task, now, device)` in `backend/src/todomad/domain/predicate.py` only. (NFR-A2; grep-testable.)
- Place all reason chip text strings in `backend/src/todomad/domain/chips.py` constants only. FE renders chip text verbatim from API response — no chip-text string literals in `frontend/src/`. (NFR-A5; grep-testable.)
- Call `current_user()` in any operation that will eventually be user-scoped (task CRUD, settings reads/writes, list endpoint). Never read user identity from any other source. (NFR-A3.)
- Use `snake_case` for JSON field names on the wire, both directions.
- Send `now` and `device` as query parameters from FE to BE on every list request. Never let the BE invent these values. (FR14, NFR-A4.)
- Treat `now` as wall-clock browser-local time (no UTC conversion). (FR28.)
- Add new functionality additively to the JSON API: new optional fields, new endpoints, never breaking renames. (NFR-A6.)
- Apply migrations at app startup via `migrations/runner.py`; never hand-edit the DB schema in code outside migration files.
- Run `ruff format` + `ruff check` before committing BE; `eslint` + `prettier` before committing FE.

**Pattern enforcement / verification:**

- The Journey 4 architectural acceptance tests (NFR-A1 through NFR-A6) are CI-grade; document them as `pytest` checks in `tests/test_architecture.py` (e.g., grep tests, import-graph tests).
- ruff and ESLint catch most code-style violations automatically.
- Pydantic strict mode catches type-coercion drift.

### Pattern Examples

**Good — repository keeps SQL contained:**

```python
# backend/src/todomad/repository.py
import sqlite3
from todomad.domain.models import Task

def list_tasks(user_id: int) -> list[Task]:
    cur = _conn().execute(
        "SELECT id, user_id, title, start_date, time_window, device, completed, created_at, updated_at "
        "FROM tasks WHERE user_id = ? ORDER BY id",
        (user_id,)
    )
    return [Task(**dict(row)) for row in cur.fetchall()]
```

```python
# backend/src/todomad/api/tasks.py — NO sqlite3 import, NO SQL
from todomad import repository, auth

@router.get("/api/tasks")
def list_endpoint(now: datetime, device: Device) -> list[TaskResponse]:
    tasks = repository.list_tasks(user_id=auth.current_user().id)
    return [annotate(t, now=now, device=device) for t in tasks]
```

**Anti-pattern — SQL leaking out of repository:**

```python
# BAD — backend/src/todomad/api/tasks.py
import sqlite3  # FORBIDDEN outside repository.py
@router.get("/api/tasks")
def list_endpoint(...):
    rows = sqlite3.connect(...).execute("SELECT * FROM tasks ...")  # NFR-A1 violation
```

**Good — chip text computed BE-side, FE renders verbatim:**

```python
# backend/src/todomad/domain/chips.py — single source
CHIP_TEMPLATES = {
    "start_date":  lambda task: f"starts {task.start_date.strftime('%a')}",
    "time_window": lambda task: f"{task.time_window} only",
    "device":      lambda task: f"{task.device} only",
}
```

```tsx
// frontend/src/components/ReasonChip.tsx — no chip text literals
export function ReasonChip({ chip }: { chip: string }) {
  return <span className="reason-chip">{chip}</span>;
}
```

**Anti-pattern — chip text literal in FE:**

```tsx
// BAD — frontend/src/components/TaskRow.tsx
{!task.is_actionable && <span>evening only</span>}  // NFR-A5 violation
```

**Good — JSON snake_case both directions:**

```ts
// frontend/src/api.ts
export type Task = {
  id: number;
  title: string;
  start_date: string | null;
  time_window: 'morning' | 'afternoon' | 'evening' | null;
  device: 'phone' | 'desktop' | 'any';
  completed: boolean;
  is_actionable: boolean;
  reason_chip: string | null;
};
```

## Project Structure & Boundaries

### Complete Project Directory Structure

```
todomad/
├── README.md
├── Dockerfile                      # multi-stage: Node FE build → Python slim runtime
├── docker-compose.yml              # local dev, mounts ./data for persistence
├── .gitignore                      # excludes data/, .env, node_modules/, dist/, __pycache__/, .venv/, *.db
├── .dockerignore                   # excludes node_modules/, .venv/, data/, tests/, .git/
│
├── data/                           # gitignored; created on first run
│   ├── todomad.db                  # SQLite single source of truth
│   └── settings.json               # JSON settings file
│
├── backend/
│   ├── pyproject.toml              # uv-managed; FastAPI, Pydantic, uvicorn, pytest, ruff, httpx
│   ├── uv.lock                     # locked deps — checked in
│   ├── .python-version             # "3.13"
│   ├── .env.example                # documents env vars; checked in
│   ├── .env                        # gitignored; local dev only
│   ├── ruff.toml                   # ruff config (or in pyproject.toml)
│   │
│   ├── src/todomad/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI app, CORS, route registration, StaticFiles mount
│   │   ├── config.py               # env var loading (TODOMAD_DB_PATH, etc.)
│   │   │
│   │   ├── api/                    # one file per resource; thin route handlers
│   │   │   ├── __init__.py
│   │   │   ├── tasks.py            # FR1–FR4, list endpoint with predicate annotation
│   │   │   ├── settings.py         # GET/PUT /api/settings
│   │   │   └── export.py           # GET /api/export (FR37)
│   │   │
│   │   ├── domain/
│   │   │   ├── __init__.py
│   │   │   ├── models.py           # Pydantic models: Task, Settings, User, Device, TimeWindow
│   │   │   ├── predicate.py        # is_actionable() — NFR-A2 home, ALL visibility logic
│   │   │   └── chips.py            # CHIP_TEMPLATES dict, compute_chip() — NFR-A5 home
│   │   │
│   │   ├── repository.py           # ALL sqlite3 imports + queries — NFR-A1 home
│   │   ├── auth.py                 # current_user() → User(id=1) — NFR-A3 home
│   │   ├── settings_store.py       # JSON file I/O for settings (named to avoid collision with api/settings.py)
│   │   │
│   │   └── migrations/
│   │       ├── __init__.py
│   │       ├── runner.py           # PRAGMA user_version check + apply pending SQL files
│   │       └── 0001_initial.sql    # creates tasks table + index
│   │
│   └── tests/
│       ├── __init__.py
│       ├── conftest.py             # pytest fixtures: tmp DB, FastAPI TestClient, frozen time
│       ├── test_predicate.py       # 7 brief acceptance scenarios verbatim
│       ├── test_chips.py           # chip text precedence tests (FR26)
│       ├── test_repository.py      # repository CRUD round-trips
│       ├── test_migrations.py      # migration runner idempotency
│       ├── test_api_tasks.py       # API integration tests for tasks routes
│       ├── test_api_settings.py    # API integration tests for settings routes
│       ├── test_api_export.py      # /api/export shape (FR37)
│       └── test_architecture.py    # NFR-A1, A2, A5 grep tests + import-graph checks
│
└── frontend/
    ├── package.json                # vite, react, react-router, typescript, vitest, @testing-library/react
    ├── package-lock.json           # locked deps — checked in
    ├── tsconfig.json               # strict mode
    ├── tsconfig.node.json          # for vite.config.ts
    ├── vite.config.ts              # Vite + Vitest config
    ├── eslint.config.js            # flat config, Vite default + react hooks
    ├── index.html                  # Vite entry
    │
    ├── src/
    │   ├── main.tsx                # React 19 root, BrowserRouter wrap, ErrorBoundary
    │   ├── App.tsx                 # layout shell, <Routes>: '/' → NowView, '/upcoming' → UpcomingView
    │   ├── api.ts                  # typed JSON client + Task, Settings, Device, TimeWindow types
    │   ├── context.ts              # computeNow() + computeDevice() (UA + viewport + settings override)
    │   │
    │   ├── views/
    │   │   ├── NowView.tsx         # FR16–FR20: filtered list, honest empty state
    │   │   ├── NowView.test.tsx    # co-located tests
    │   │   ├── UpcomingView.tsx    # FR21–FR27: all tasks, day-grouped, infinite scroll, chips
    │   │   └── UpcomingView.test.tsx
    │   │
    │   ├── components/
    │   │   ├── TaskRow.tsx         # FR1–FR4: edit, complete, delete inline
    │   │   ├── TaskRow.test.tsx
    │   │   ├── TaskForm.tsx        # FR5–FR8: title + 3 context fields
    │   │   ├── TaskForm.test.tsx
    │   │   ├── ReasonChip.tsx      # FR24–FR27: renders BE-supplied chip text verbatim
    │   │   ├── ReasonChip.test.tsx
    │   │   ├── DemoControls.tsx    # FR32–FR34: collapsible now/device override
    │   │   ├── DemoControls.test.tsx
    │   │   └── ErrorBoundary.tsx   # global render-tree error catch
    │   │
    │   ├── styles/
    │   │   └── global.css
    │   │
    │   └── assets/                 # images/icons if any (none in V1)
    │
    └── tests/                      # only used for cross-component / integration tests if needed
```

### Architectural Boundaries

**API boundaries (BE-internal):**

The backend has three concentric layers. Imports flow inward only — outer layers may import inner, never the reverse.

```
┌───────────────────────────────────────────────────────────────┐
│  api/  (FastAPI route handlers)                               │
│   ├── imports: domain.*, repository, auth, settings_store     │
│   └── responsibility: HTTP I/O, request validation, status    │
│                       codes. NO business logic. NO SQL.       │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │  domain/  (predicate + models + chips)                  │  │
│  │   ├── imports: stdlib, pydantic                         │  │
│  │   └── pure functions, no I/O. Predicate is a single     │  │
│  │       named function (NFR-A2).                          │  │
│  │  ┌───────────────────────────────────────────────────┐  │  │
│  │  │  repository.py  (ONLY sqlite3 importer, NFR-A1)   │  │  │
│  │  │  + auth.py + settings_store.py + migrations/      │  │  │
│  │  │  Persistence layer — DB + file I/O.               │  │  │
│  │  └───────────────────────────────────────────────────┘  │  │
│  └─────────────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────────┘
```

**FE↔BE boundary:**

- Single integration point: HTTP/JSON over `/api/*`.
- FE owns: `now` computation, device detection, view rendering, user input, route navigation.
- BE owns: persistence, predicate evaluation, chip text composition, schema migrations, validation.
- The boundary is the JSON wire format defined in the API spec.

**Component boundaries (FE):**

- `views/` are routed top-level. They orchestrate fetches + state and compose `components/`.
- `components/` are leaf UI. They receive props, emit events; they do not fetch.
- `api.ts` is the only module that calls `fetch()`. Components and views call functions in `api.ts`.
- `context.ts` is the only module computing `now` and `device`; all other code consumes its functions.

**Data boundaries:**

- `tasks` table — owned by `repository.py`. Read/write via repository functions only.
- `settings.json` — owned by `settings_store.py`. Read/write via that module only.
- Schema version (`PRAGMA user_version`) — owned by `migrations/runner.py`.

### Requirements to Structure Mapping

**FR1–FR4 (Task CRUD):**

- BE: `api/tasks.py` (route handlers), `repository.py` (`create_task`, `update_task`, `delete_task`, `set_completed`)
- FE: `components/TaskForm.tsx`, `components/TaskRow.tsx`, `views/NowView.tsx`
- Tests: `tests/test_api_tasks.py`, `tests/test_repository.py`, `frontend/src/components/TaskRow.test.tsx`

**FR5–FR9 (Task fields, persistence):**

- BE: `domain/models.py` (`Task` Pydantic model), `migrations/0001_initial.sql` (schema)
- FE: `api.ts` (`Task` TS type), `components/TaskForm.tsx`

**FR10–FR15 (Predicate evaluation):**

- BE: `domain/predicate.py` (`is_actionable`), `domain/models.py` (`TimeWindow` enum + `TIME_WINDOWS` constant)
- Tests: `tests/test_predicate.py` — 7 brief acceptance scenarios live here, written first

**FR16–FR20 (Now view):**

- BE: `api/tasks.py` list endpoint annotates each task with `is_actionable` + `reason_chip`
- FE: `views/NowView.tsx` (filters response client-side to actionable only)
- Tests: `frontend/src/views/NowView.test.tsx`

**FR21–FR27 (Upcoming view + chips):**

- BE: `domain/chips.py` (`CHIP_TEMPLATES`, `compute_chip`), list endpoint includes `reason_chip` for non-actionable tasks
- FE: `views/UpcomingView.tsx`, `components/ReasonChip.tsx`
- Tests: `tests/test_chips.py` (precedence FR26), `frontend/src/views/UpcomingView.test.tsx`

**FR28–FR31 (Time & device context):**

- FE: `context.ts` (UA + viewport + settings override resolution); request payload built in `api.ts`
- BE: `api/tasks.py` accepts `now` + `device` query params; `domain/models.py` validates
- Tests: device detection unit tests can mock `navigator.userAgent` in `context.ts` tests

**FR32–FR34 (Demo affordance):**

- FE: `components/DemoControls.tsx` (collapsible UI), `context.ts` (override-aware)
- BE: nothing — demo controls just modify the values FE sends in `?now=...&device=...`
- Tests: `DemoControls.test.tsx`

**FR35–FR36 (Persistence):**

- BE: `repository.py` (transactional writes per NFR-R3), `settings_store.py` (atomic temp-file rename)
- Verified by `tests/test_repository.py` (round-trip across simulated restart)

**FR37 (JSON export):**

- BE: `api/export.py` (`GET /api/export` returns full task dump)
- FE: button in settings panel or app shell that triggers download
- Tests: `tests/test_api_export.py`

**NFR-A1 (no SQL outside repository):** verified by `tests/test_architecture.py` — greps `import sqlite3` and SQL keywords across `src/todomad/` excluding `repository.py` and `migrations/`.

**NFR-A2 (predicate uniqueness):** verified by `tests/test_architecture.py` — greps for visibility/actionability terms outside `domain/predicate.py`.

**NFR-A3 (`current_user()` discipline):** verified by `tests/test_architecture.py` — every `repository` function signature accepts `user_id` and never reads it from a request directly; route handlers obtain it from `auth.current_user()`.

**NFR-A4 (JSON-only contract):** verified by absence of HTML templating engines in `pyproject.toml` and absence of GraphQL/RPC dependencies.

**NFR-A5 (chip vocabulary single source):** verified by `tests/test_architecture.py` — greps chip text strings (`"only"`, `"starts"`) across `frontend/src/` excluding test files; should return zero matches in production code.

**NFR-A6 (additive API):** verified at PR-review time, not test-time. Documented as a contributor rule.

### Integration Points

**Internal communication (FE):**

- `view` ↔ `api.ts` — function calls, typed request/response
- `view` ↔ `components` — props (data) and callbacks (events) only
- All components ↔ `context.ts` — call `computeNow()` / `computeDevice()` as needed

**Internal communication (BE):**

- `api/*.py` ↔ `repository.py` — function calls; repository accepts/returns Pydantic models
- `api/*.py` ↔ `domain/predicate.py` — pure function call after fetching tasks
- `api/*.py` ↔ `domain/chips.py` — pure function call when annotating non-actionable tasks
- `api/*.py` ↔ `auth.current_user()` — every user-scoped operation

**External integrations (V1):** none. No third-party APIs, no external services, no telemetry. The container is fully self-contained except for incoming HTTP requests on its bound port.

**Data flow — list request lifecycle (the hottest path):**

```
1. User navigates to NowView (or refreshes)
2. NowView mounts → effect calls api.fetchTasks()
3. api.ts: build URL with now=context.computeNow(), device=context.computeDevice()
4. fetch GET /api/tasks?now=...&device=...
5. FastAPI: validate query params via Pydantic
6. tasks.list_endpoint:
     user = auth.current_user()
     tasks = repository.list_tasks(user.id)         # SQL only here
     return [annotate(t, now, device) for t in tasks]
       where annotate uses predicate.is_actionable + chips.compute_chip
7. Response: JSON array, each task with is_actionable + reason_chip
8. NowView: filter response where is_actionable=true, render
   UpcomingView (if active): render all, group by day, render chips for non-actionable
```

### File Organization Patterns

**Configuration files:**

- Build / package: `backend/pyproject.toml`, `frontend/package.json` — both at the language-root, not the project-root. Keeps mono-repo discipline.
- Tooling: `backend/ruff.toml` (or in pyproject), `frontend/eslint.config.js`, `frontend/tsconfig.json`.
- Container: `Dockerfile`, `docker-compose.yml`, `.dockerignore` at project root.
- Environment: `backend/.env.example` checked in (template), `backend/.env` gitignored. No frontend env in V1.
- VCS: `.gitignore` at project root, comprehensive (excludes `data/`, `__pycache__/`, `.venv/`, `node_modules/`, `dist/`, build artifacts).

**Source organization:**

- BE: layered (api → domain → repository), files-by-resource within `api/`. Single `repository.py` (one file, all SQL) — flat, not subdivided.
- FE: organized by role (`views/`, `components/`, top-level shared modules). Not feature-folders — V1 surface is too small to benefit.

**Test organization:**

- BE: dedicated `tests/` mirror of source structure. pytest auto-discovers `test_*.py`.
- FE: co-located `*.test.tsx` next to the file under test. Vitest auto-discovers.
- Architecture/seam acceptance tests: `backend/tests/test_architecture.py` — runs in the same pytest pass as functional tests, so seam violations fail CI alongside test failures.

**Asset organization:** `frontend/src/assets/` for any bundled images/icons. None in V1.

### Development Workflow Integration

**Local development:**

- BE: from `backend/`, `uv run uvicorn todomad.main:app --reload --port 8000`. Reads `backend/.env`. Connects to `./data/todomad.db` (created if absent via migrations).
- FE: from `frontend/`, `npm run dev`. Vite dev server on port 5173 with HMR. Calls FE → `http://localhost:8000/api/*` (CORS allow-listed for `http://localhost:5173` via `TODOMAD_CORS_ORIGINS`).

**Build process:**

- FE: `npm run build` produces `frontend/dist/` with hashed assets, ready for static serving.
- BE: no build step (pure Python). `uv sync --frozen` installs locked deps.
- Combined: `docker build -t todomad .` runs both stages and produces a single image.

**Deployment structure:**

- One container, one port (8000), one mounted volume (`./data` → `/data`).
- `docker run -v ./data:/data -p 8000:8000 todomad` is the entire deploy command.
- `docker-compose.yml` provides the same wiring for local dev convenience.
- Configuration is env-only (`TODOMAD_DB_PATH`, `TODOMAD_SETTINGS_PATH`, `TODOMAD_CORS_ORIGINS`). No config file at runtime.

**Production runtime path:**

```
docker run → uvicorn starts → FastAPI app loads
  → main.py imports config.py (reads env vars)
  → main.py runs migrations.runner.apply_pending() against TODOMAD_DB_PATH
  → main.py mounts /api/* routers + StaticFiles for frontend/dist/
  → uvicorn binds 0.0.0.0:8000, ready to serve.
```

## Architecture Validation Results

### Coherence Validation ✅

**Decision Compatibility:**

All technology choices interoperate without conflict:

- Python 3.13 + FastAPI 0.136.1 + Pydantic v2 + uv 0.5+ — current, mutually compatible, idiomatic 2026 Python stack.
- React 19.2 + Vite 6 + TypeScript strict — current, mutually compatible, canonical 2026 React stack.
- SQLite (stdlib `sqlite3`) + Pydantic models as repository return type — no ORM means no schema-version skew between Python types and SQL DDL; the migration runner is the single source of truth.
- Single Docker container with FastAPI serving both `/api/*` and the built FE static files — no inter-service communication, no shared DB across services.
- snake_case JSON wire format aligns with Python's natural casing AND is accepted by TypeScript strict types verbatim — zero conversion middleware on either side.
- ISO 8601 datetime strings *without* `Z` suffix correctly represent browser-local time per FR28; server treats them as wall-clock values, no timezone parsing.

**Pattern Consistency:**

- PEP 8 (Python) + standard React/TS conventions (frontend) align with the chosen tech stack.
- The 3-layer BE structure (api → domain → repository) maps directly to filesystem layout.
- NFR-A1–A6 enforcement via grep tests in `test_architecture.py` is consistent with the "no SQL outside repository", "no chip text outside chips.py", "predicate uniqueness" rules.
- Page-load refresh model (FR20) is consistent with the "no global FE state library" decision — no cache invalidation infrastructure needed.

**Structure Alignment:**

- Every FR/NFR has a named file or module that owns it (see Requirements-to-Structure mapping in the Project Structure section).
- Architectural seams (NFR-A1–A6) are physically realized as single-file/single-function homes, not aspirational rules.
- The Docker volume mount (`./data` → `/data`) aligns with `TODOMAD_DB_PATH` and `TODOMAD_SETTINGS_PATH` defaults — single config truth.

### Requirements Coverage Validation ✅

**Functional Requirements (37/37 covered):**

| FR group | Architectural support |
|----------|----------------------|
| FR1–FR4 (Task CRUD) | `api/tasks.py` + `repository.py` + FE `TaskForm`, `TaskRow` |
| FR5–FR9 (Task fields, persistence) | `domain/models.py` + `migrations/0001_initial.sql` + Pydantic strict mode |
| FR10–FR15 (Predicate evaluation) | `domain/predicate.py` (single named function) + `domain/models.py` (TIME_WINDOWS constant) |
| FR16–FR20 (Now view) | `api/tasks.py` list endpoint annotates; FE `views/NowView.tsx` filters; FR20 page-load model is naturally enforced by the no-cache-layer FE |
| FR21–FR27 (Upcoming view + chips) | `domain/chips.py` (CHIP_TEMPLATES + compute_chip with FR26 precedence) + FE `views/UpcomingView.tsx`, `components/ReasonChip.tsx` |
| FR28–FR31 (Time & device) | FE `context.ts` (UA + viewport + settings override) → request payload via `api.ts` |
| FR32–FR34 (Demo affordance) | FE `components/DemoControls.tsx` modifies values that `context.ts` returns |
| FR35–FR37 (Persistence + export) | SQLite + atomic JSON file writes + `api/export.py` |

**Non-Functional Requirements (18/18 covered):**

| NFR group | Architectural support |
|-----------|----------------------|
| NFR-P1–P4 (Performance) | Simple stack + page-load model + no concurrent-user scope; meets perceptive bar |
| NFR-S1–S5 (Security) | Documented V1 posture: no auth, loopback/private only, plaintext SQLite, no telemetry; explicit and acknowledged |
| NFR-R1–R4 (Reliability) | Single SQLite source; transactional repository writes; no backups by design (JSON export is the only data-portability tool); last-write-wins acknowledged |
| NFR-A1 (No SQL outside repository) | Enforced by `tests/test_architecture.py` grep test |
| NFR-A2 (Predicate uniqueness) | Enforced by `tests/test_architecture.py` grep test |
| NFR-A3 (`current_user()` discipline) | Repository signatures all accept `user_id`; structural enforcement |
| NFR-A4 (JSON-only contract) | No HTML templating in `pyproject.toml`; FastAPI + StaticFiles only |
| NFR-A5 (Chip vocabulary single source) | BE-computed chip text shipped in API response; grep-tested for FE absence |
| NFR-A6 (Additive API) | No URL versioning, contributor rule documented, optional Pydantic fields throughout |
| NFR-X1–X3 (Accessibility) | Semantic HTML hygiene only (no formal tier required for V1) |

### Implementation Readiness Validation ✅

**Decision Completeness:**

- All critical decisions documented with verified versions: Python 3.13, FastAPI 0.136.1, Pydantic v2, uv (current), React 19.2, Vite 6, TypeScript strict.
- Implementation patterns cover naming, structure, format, communication, and process — all major conflict points addressed.
- Consistency rules are enforceable: ruff + ESLint catch style; `test_architecture.py` catches seam violations; Pydantic strict mode catches type-coercion drift.
- Pattern examples (good + anti-pattern) provided for the load-bearing rules (NFR-A1, NFR-A5, JSON snake_case).

**Structure Completeness:**

- Complete project tree at `todomad/` root, covering both `backend/` and `frontend/` and all root-level config files (Dockerfile, docker-compose.yml, .gitignore, .dockerignore).
- Every FR group maps to specific files; every NFR-A constraint maps to a single named home.
- Component boundaries (api → domain → repository) are physically realized in directory structure.
- Integration points specified in Data Flow section (the list-request lifecycle is fully traced).

**Pattern Completeness:**

- Naming: DB, API, JSON wire, Python, TypeScript, file naming, migration files — all conventions specified.
- Format: response shapes (no envelope), error shapes (FastAPI default), datetime format (browser-local, no Z), null handling, Pydantic strict mode — all specified.
- Process: BE error handling, FE error boundaries, loading states, validation timing — all specified.
- Communication: state updates immutable, FE pull → BE respond, no event system in V1 — explicit.

### Gap Analysis Results

**Critical gaps:** None. All blocking decisions made; all FR/NFR coverage confirmed.

**Important gaps:** None. The architecture is implementation-ready as documented.

**Minor gaps / future enhancements (intentionally deferred to V2+, not blockers):**

- **No `/healthz` endpoint** — flagged as easy V2 add when monitoring lands.
- **No CI/CD pipeline** — explicit V1 stance (single dev, no team). When V2 introduces auth, GitHub Actions running the test suite + Docker build is the natural addition.
- **No formal accessibility audit** — explicit V1 stance per NFR-X3, gated on V2 multi-user feature.
- **No data backup mechanism** — explicit V1 stance per NFR-R1/R2; JSON export is the user's data-portability tool. User accepts responsibility.
- **Settings file lifecycle** — implementation detail to resolve in story 1: `settings_store.py` should write defaults eagerly at app startup if `settings.json` is absent, not lazily on first PUT. Single line in `main.py` startup.

### Validation Issues Addressed

- **Endpoint surface redundancy:** Removed `POST /api/tasks/{id}/complete` from the endpoint surface; `PATCH /api/tasks/{id}` with `{"completed": true|false}` covers both FR2 (edit any field) and FR3 (complete/revert) cleanly. The endpoint table in *Core Architectural Decisions > API & Communication Patterns* has been updated.

### Architecture Completeness Checklist

**Requirements Analysis**

- [x] Project context thoroughly analyzed
- [x] Scale and complexity assessed
- [x] Technical constraints identified
- [x] Cross-cutting concerns mapped

**Architectural Decisions**

- [x] Critical decisions documented with versions
- [x] Technology stack fully specified
- [x] Integration patterns defined
- [x] Performance considerations addressed

**Implementation Patterns**

- [x] Naming conventions established
- [x] Structure patterns defined
- [x] Communication patterns specified
- [x] Process patterns documented

**Project Structure**

- [x] Complete directory structure defined
- [x] Component boundaries established
- [x] Integration points mapped
- [x] Requirements to structure mapping complete

### Architecture Readiness Assessment

**Overall Status:** READY FOR IMPLEMENTATION

**Confidence Level:** High. All 16 checklist items confirmed. No critical or important gaps. The minor deferred items (healthz, CI/CD, a11y audit, backups) are explicit V1 stances that align with the brief and PRD posture, not oversights.

**Key Strengths:**

- **Architectural seams are testable, not aspirational.** NFR-A1, A2, A3, A5 each have a single named code home that's grep-testable in `tests/test_architecture.py`. Journey 4 has a CI gate, not just a code-review intention.
- **The predicate is one function with one call site.** Extending V2 conditions (calendar, location, energy) is a clearly bounded edit — exactly what the brief promised.
- **JSON wire format is fully specified.** A future CLI/Raycast/native frontend can be built using only the OpenAPI schema FastAPI auto-generates, with zero BE changes.
- **Anti-features have no scaffolding.** No half-built websocket plumbing, no auth scaffold pretending to be hard, no AI-scheduler hooks. The architecture is honest about what V1 is and isn't.
- **Implementation sequence is risk-ordered.** Predicate + 7 acceptance tests come first, before any API or FE work. Per PRD risk mitigation, wrong predicate semantics is silent product failure — putting it first prevents that.
- **The 8-hour timebox is respected by the architecture.** No SQLAlchemy/Alembic, no Tailwind, no React Hook Form, no global state library, no GraphQL, no microservices — every "boring" choice was deliberate.

**Areas for Future Enhancement (V2+):**

- Recurring tasks (first V2 priority per brief; new FR group + new schema migration)
- Auth + multi-user (`current_user()` upgrade + `user_id` non-null backfill — exactly the scope predicted by NFR-A3)
- Calendar busy/free as a fourth `is_actionable()` clause (exactly the scope predicted by NFR-A2 — Journey 4 is the acceptance test for this V2)
- HTTPS via reverse proxy (Caddy/nginx), gated on V2 auth
- `/healthz` endpoint for monitoring
- SQLAlchemy + Alembic migration *if* Postgres ever lands (the repository-layer seam keeps this a single-file change per NFR-A1)
- Additional frontends (CLI, Raycast extension, native mobile) — possible because of the JSON API contract, no BE changes required

### Implementation Handoff

**AI Agent / Implementer Guidelines:**

- Read this document end-to-end before writing code. The architecture is dense for a one-day build because the seam discipline is load-bearing.
- Follow the implementation sequence in *Core Architectural Decisions > Decision Impact Analysis*. Predicate + 7 acceptance scenarios come **first**.
- Never put SQL outside `repository.py`. Never put visibility logic outside `predicate.py`. Never put chip text strings in the FE. These are grep-tested.
- When in doubt about file layout, consult *Project Structure & Boundaries > Requirements to Structure Mapping* — every FR has a named home.
- API requests for the list endpoint MUST carry `now` and `device` query params. The server has no clock and no device-detection.

**First Implementation Priority:**

Project initialization is story 1. Run from project root:

```bash
mkdir backend && cd backend
uv init --package todomad
uv add fastapi 'uvicorn[standard]' pydantic
uv add --dev pytest ruff httpx
cd ..

npm create vite@latest frontend -- --template react-ts
cd frontend && npm install
cd ..

# Then scaffold the directory structure per Project Structure section,
# write the migration runner + 0001_initial.sql, write the predicate tests
# from the 7 brief acceptance scenarios, and commit. Story 1 done.
```
