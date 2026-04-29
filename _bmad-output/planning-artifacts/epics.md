---
stepsCompleted:
  - step-01-validate-prerequisites
  - step-02-design-epics
  - step-03-create-stories
  - step-04-final-validation
inputDocuments:
  - _bmad-output/planning-artifacts/prd.md
  - _bmad-output/planning-artifacts/architecture.md
---

# todomad - Epic Breakdown

## Overview

This document provides the complete epic and story breakdown for todomad, decomposing the requirements from the PRD and Architecture into implementable stories.

## Requirements Inventory

### Functional Requirements

**Task Management**

- **FR1:** User can create a task with a title (required) and optional context fields.
- **FR2:** User can edit any field of an existing task at any time.
- **FR3:** User can mark a task as complete, and can revert a completed task back to incomplete.
- **FR4:** User can permanently delete a task.
- **FR5:** Each task has three optional context fields: `start_date`, `time_window`, `device`.
- **FR6:** `start_date` accepts a single date value or null. Null means "no start-date constraint."
- **FR7:** `time_window` accepts a single-select value from the named window vocabulary (`morning`, `afternoon`, `evening`) or null. Null means "no time-window constraint."
- **FR8:** `device` accepts one of `phone`, `desktop`, or `any`. The value `any` means "no device constraint."
- **FR9:** Incomplete tasks remain in the system indefinitely; the system does not auto-archive, auto-fail, or pressure-rollover incomplete tasks.

**Predicate Evaluation**

- **FR10:** System evaluates a single canonical actionability predicate of shape `is_actionable(task, now, device) -> bool` for every task at every render request.
- **FR11:** The predicate returns true if and only if all three context conditions pass (logical AND across `start_date`, `time_window`, `device`).
- **FR12:** A task with all three context fields unset (or `device = any`) is always actionable.
- **FR13:** `time_window` uses inclusive-start, exclusive-end interval semantics. At 12:00:00 sharp, a `morning` task is no longer actionable.
- **FR14:** The predicate evaluates against `now` and `device` values supplied by the client request, not against a server-side clock or server-side device detection.
- **FR15:** Hard-coded V1 time windows: `morning` = 06:00–12:00, `afternoon` = 12:00–18:00, `evening` = 18:00–23:00.

**Now View**

- **FR16:** Now view is the application's default landing surface.
- **FR17:** Now view displays only tasks for which the predicate evaluates true at page-load time.
- **FR18:** Now view renders an honest empty state when zero tasks are actionable. It does NOT fall back to showing all tasks, suggested tasks, or any non-actionable substitute.
- **FR19:** User can mark a task complete directly from Now view without navigating away.
- **FR20:** Now view computes the predicate at page-load only. There is no live re-evaluation while the page is open (no clock-tick refresh, no websocket updates).

**Upcoming View**

- **FR21:** User can navigate from Now view to Upcoming view and back without losing scroll position or state.
- **FR22:** Upcoming view displays all tasks (both actionable and non-actionable), grouped by day, in chronological order.
- **FR23:** Upcoming view supports infinite scroll across forward dates (Todoist-style).
- **FR24:** Every non-actionable task in Upcoming view displays a reason chip explaining why it is hidden from Now.
- **FR25:** Reason chip vocabulary follows V1 conventions: `starts {weekday}`, `{window} only`, `{device} only`.
- **FR26:** When a task is non-actionable by multiple conditions, the chip displays the *first-failing* condition only, using precedence: device > time_window > start_date.
- **FR27:** No non-actionable task may appear in Upcoming view without a reason chip. (A chip-less suppression is a defect.)

**Time & Device Context**

- **FR28:** System uses browser-local-time as the authoritative `now` value supplied to the predicate.
- **FR29:** System auto-detects the user's current device class (`phone` or `desktop`) using user-agent and viewport-width signals.
- **FR30:** User can manually override the auto-detected device class via a settings control. *(Growth — drop-if-tight: ship auto-detect only.)*
- **FR31:** User can define a custom label for their device class (e.g., displaying "iPhone" instead of "phone"). *(Growth — drop-if-tight: ship default labels only.)*

**Demo Affordance**

- **FR32:** User can override the simulated `now` time used by the predicate via demo controls. *(Growth — promoted from Should toward MVP-adjacent on strength of Journey 3; drop-if-tight: demo with already-passed start dates and dev-tool device toggle.)*
- **FR33:** User can override the simulated device class used by the predicate via the same demo controls.
- **FR34:** Demo controls are always present in the UI but collapsed by default; expanding them does not navigate away from the current view.

**Data Persistence & Export**

- **FR35:** System persists all tasks across browser sessions and server restarts.
- **FR36:** System persists user settings (device override, custom labels) across sessions.
- **FR37:** User can export all tasks as a single JSON file with one click. *(Growth.)*

### NonFunctional Requirements

**Performance**

- **NFR-P1:** Task capture (from click-new-task to task persisted and visible in Upcoming) feels instantaneous to the user — no observable lag on a modern laptop or phone.
- **NFR-P2:** Now view first paint after page load completes within ~500ms for typical V1 task counts (hundreds of tasks).
- **NFR-P3:** Predicate evaluation is not a bottleneck. For task counts <10k, predicate evaluation across the full set is negligible (<10ms total).
- **NFR-P4:** No concurrent-user performance requirements exist (single-user product).

**Security & Data Privacy**

- **NFR-S1:** Stated V1 security posture: anyone with network access to the URL can read, create, modify, and delete tasks.
- **NFR-S2:** V1 MUST be deployed only to loopback (127.0.0.1) or a private network the user controls. Public-internet deployment of V1 is unsupported.
- **NFR-S3:** Adding a shared-secret token before public deployment is a minimum prerequisite — but is out of V1 scope.
- **NFR-S4:** V1 makes no encryption-at-rest commitment; SQLite file on disk is plaintext. JSON export inherits this property.
- **NFR-S5:** No PII leaves the user's machine. No telemetry, no analytics, no error reporting to a remote service in V1.

**Reliability & Data Stewardship**

- **NFR-R1:** Single SQLite file is the single source of truth. No replication, no sync, no automated backups.
- **NFR-R2:** Data-loss mitigation is the user's responsibility. The Growth-tier JSON export feature (FR37) is the only built-in data-portability tool.
- **NFR-R3:** Server restart must not corrupt or lose persisted task or settings data (transactional writes for any state-changing operation).
- **NFR-R4:** Concurrent write conflict handling is not required; last-write-wins is acceptable.

**Architectural Cleanliness**

- **NFR-A1:** All task data access (reads and writes) routes through a single repository module. No inline SQL in route handlers, controllers, view code, or any other layer.
- **NFR-A2:** The actionability predicate exists as a single named function `is_actionable(task, now, device)` with a stable signature. New suppression conditions extend this function.
- **NFR-A3:** A `current_user()` function exists and is called by every operation that will eventually be user-scoped.
- **NFR-A4:** The frontend communicates with the backend exclusively via JSON over HTTP. No shared models, no SSR-coupled HTML, no GraphQL, no RPC framework.
- **NFR-A5:** The reason-chip vocabulary lives in a single shared constant. Chip text never appears as a string literal in view-rendering code.
- **NFR-A6:** API design is additive-friendly: new fields are optional, new endpoints are additive, breaking renames are forbidden in V1's contract.

**Accessibility**

- **NFR-X1:** Use semantic HTML elements appropriately (headings hierarchical, buttons for actions, anchors for navigation, form labels associated with inputs).
- **NFR-X2:** Keyboard-only operation for Now/Upcoming view is supported via browser-default behaviors.
- **NFR-X3:** No screen reader testing, no high-contrast theme, no formal a11y audit required for V1.

### Additional Requirements

**Greenfield project initialization (from Architecture):**

- Project must be hand-scaffolded from `uv init` (backend) and `npm create vite@latest` (frontend). No starter template inherited. This is **Epic 1 Story 1**.
- Backend stack: Python 3.13, FastAPI, Pydantic v2 (strict mode), uvicorn, pytest, ruff, httpx.
- Frontend stack: React 19.2, Vite 6, TypeScript (strict), React Router v7, Vitest, React Testing Library.

**Project structure:**

- Three-layer backend: `api/` (route handlers) → `domain/` (predicate, chips, models) → `repository.py` (SQL home) + `auth.py` + `settings_store.py` + `migrations/`.
- Frontend organized by role: `views/`, `components/`, top-level `api.ts`, `context.ts`.
- Tests: backend mirrored under `backend/tests/`; frontend co-located `*.test.tsx`.

**Data layer:**

- SQLite via stdlib `sqlite3` (no SQLAlchemy). Repository module is the abstraction.
- Hand-rolled migration runner using SQLite `PRAGMA user_version`; numbered SQL files in `backend/src/todomad/migrations/`.
- Settings stored in a separate JSON file (`settings.json`) with atomic temp-file-rename writes.

**API contract:**

- REST over JSON, no URL versioning, OpenAPI auto-generated by FastAPI.
- Endpoints: `GET /api/tasks` (with `now` + `device` query params), `POST /api/tasks`, `PATCH /api/tasks/{id}`, `DELETE /api/tasks/{id}`, `GET /api/settings`, `PUT /api/settings`, `GET /api/export`.
- snake_case JSON wire format both directions.
- Datetimes as ISO 8601 wall-clock strings without `Z` or offset (browser-local time per FR28).

**BE-computed chip text:** Chip strings are composed in `backend/src/todomad/domain/chips.py` and shipped in the API response; frontend renders verbatim. This satisfies NFR-A5 across the Python/TypeScript language boundary.

**Test-first predicate:** The 7 brief acceptance scenarios become pytest test cases in `tests/test_predicate.py` written **before** the predicate is implemented. This is the non-negotiable acceptance gate from PRD risk mitigation.

**Architecture acceptance tests:** `backend/tests/test_architecture.py` enforces NFR-A1, NFR-A2, NFR-A5 via grep-style import/string scans. Runs in the same pytest pass as functional tests.

**Configuration & deployment:**

- Three env vars only: `TODOMAD_DB_PATH`, `TODOMAD_SETTINGS_PATH`, `TODOMAD_CORS_ORIGINS`.
- Single multi-stage Dockerfile: Node build → Python slim runtime, FastAPI serves both `/api/*` and the built FE static files on one port.
- `docker-compose.yml` for local dev convenience; mounts `./data/` for SQLite + settings persistence.
- No CI/CD pipeline in V1.

**Code quality tooling:**

- Backend: `ruff format` + `ruff check` (replaces black/isort/flake8/pyupgrade).
- Frontend: ESLint + Prettier (Vite defaults).
- Optional pre-commit hooks (story 1 decision).

**CORS:** FastAPI `CORSMiddleware` with origins from `TODOMAD_CORS_ORIGINS` (default `http://localhost:5173` in dev, empty in production since FE/BE share an origin in Docker).

**Migrations applied at app startup** via `migrations/runner.py`; never hand-edit DB schema outside migration files.

### UX Design Requirements

*(No standalone UX design document exists for V1. UX patterns are specified inline in the PRD — reason chip vocabulary, demo controls collapse-by-default, honest empty state — and are captured as functional requirements FR16–FR27 and FR32–FR34.)*

### FR Coverage Map

- **FR1:** Epic 1 — User creates a task with title + optional context fields
- **FR2:** Epic 1 — User edits any task field
- **FR3:** Epic 1 — User marks task complete / reverts
- **FR4:** Epic 1 — User deletes task
- **FR5:** Epic 1 — Three optional context fields (start_date, time_window, device)
- **FR6:** Epic 1 — start_date accepts date or null
- **FR7:** Epic 1 — time_window accepts named window or null
- **FR8:** Epic 1 — device accepts phone/desktop/any
- **FR9:** Epic 1 — incomplete tasks persist indefinitely (no auto-archive)
- **FR10:** Epic 1 — single canonical is_actionable() predicate
- **FR11:** Epic 1 — predicate logical AND across all three conditions
- **FR12:** Epic 1 — unset/any fields = always actionable
- **FR13:** Epic 1 — inclusive-start, exclusive-end interval semantics
- **FR14:** Epic 1 — predicate uses client-supplied now and device
- **FR15:** Epic 1 — hard-coded V1 time windows (06–12, 12–18, 18–23)
- **FR16:** Epic 1 — Now view is default landing surface
- **FR17:** Epic 1 — Now view shows only predicate-true tasks
- **FR18:** Epic 1 — Now view honest empty state
- **FR19:** Epic 1 — Mark complete from Now view inline
- **FR20:** Epic 1 — page-load-only predicate evaluation
- **FR21:** Epic 2 — Navigate Now ↔ Upcoming preserving state
- **FR22:** Epic 2 — Upcoming view shows all tasks, day-grouped, chronological
- **FR23:** Epic 2 — Upcoming infinite scroll forward
- **FR24:** Epic 2 — Reason chip on every non-actionable task in Upcoming
- **FR25:** Epic 2 — Chip vocabulary (`starts {weekday}`, `{window} only`, `{device} only`)
- **FR26:** Epic 2 — First-failing chip with precedence device > window > start_date
- **FR27:** Epic 2 — No chipless suppression
- **FR28:** Epic 1 — Browser-local-time as authoritative `now`
- **FR29:** Epic 1 — UA + viewport device auto-detection
- **FR30:** Epic 4 — Manual device override (Growth)
- **FR31:** Epic 4 — Custom device label (Growth)
- **FR32:** Epic 3 — Override simulated `now` via demo controls
- **FR33:** Epic 3 — Override simulated device via demo controls
- **FR34:** Epic 3 — Demo controls always present, collapsed by default
- **FR35:** Epic 1 — Tasks persist across sessions and restarts
- **FR36:** Epic 4 — Settings persist across sessions
- **FR37:** Epic 4 — JSON export (Growth)

## Epic List

### Epic 1: Foundation, Task Capture & Now View — *Calm Tuesday*

Deliver the heart of todomad: the user can capture tasks with three context fields, the predicate filters them, and the Now view shows only what's actionable right now on this device. Anchored on Journey 1 from the PRD. Without this epic, todomad isn't todomad — the predicate IS the product.

**FRs covered:** FR1, FR2, FR3, FR4, FR5, FR6, FR7, FR8, FR9, FR10, FR11, FR12, FR13, FR14, FR15, FR16, FR17, FR18, FR19, FR20, FR28, FR29, FR35

**NFRs anchored:** NFR-A1 (no SQL outside repository), NFR-A2 (predicate uniqueness), NFR-A3 (current_user discipline), NFR-A4 (JSON-only contract), NFR-A5 (chip vocabulary BE locus), NFR-A6 (additive API design); plus stance-based NFR-P1, P3, R1, R3, R4, S1, S2, S4, S5, X1, X2.

### Epic 2: Upcoming View & Trust Chips — *Wednesday Trust Test*

Deliver the trust mechanic: every non-actionable task is visible in Upcoming with a reason chip explaining why it's hidden from Now. Anchored on Journey 2 from the PRD. Without this epic, suppression is indistinguishable from data loss.

**FRs covered:** FR21, FR22, FR23, FR24, FR25, FR26, FR27

**NFRs anchored:** NFR-A5 (FE rendering verbatim — grep-tested for absence of chip text in FE).

### Epic 3: Demo Affordance — *60-Second Convert*

Deliver the demo experience: a collapsible always-present panel lets the user override simulated `now` and device class to demonstrate suppression behaviour live. Anchored on Journey 3 from the PRD; promoted from Growth toward MVP-adjacent because the demo IS the product validation moment.

**FRs covered:** FR32, FR33, FR34

### Epic 4: Settings, Device Override & Data Portability — *Growth Polish*

Deliver the Growth-tier features: persistent user settings (manual device override, custom device label) and one-click JSON export of all tasks. All stories in this epic are pre-committed drop-if-tight if the timebox runs over, with named fallbacks per the PRD.

**FRs covered:** FR30, FR31, FR36, FR37

## Epic 1: Foundation, Task Capture & Now View — *Calm Tuesday*

Deliver the heart of todomad: the user can capture tasks with three context fields, the predicate filters them, and the Now view shows only what's actionable right now on this device. Anchored on Journey 1 from the PRD. Without this epic, todomad isn't todomad — the predicate IS the product.

### Story 1.1: Project Initialization & Architecture Seam Tests

As the builder,
I want a fully scaffolded greenfield project with linting, test runners, and architecture seam tests in place,
So that every subsequent story adds product behaviour without re-litigating structural decisions, and seam violations fail loudly the moment they're introduced.

**Acceptance Criteria:**

**Given** an empty project directory
**When** `uv init --package todomad` is run in `backend/` and `npm create vite@latest frontend -- --template react-ts` is run at the project root
**Then** `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json`, and `frontend/package-lock.json` exist
**And** the dependency sets match the Architecture spec (FastAPI, uvicorn, Pydantic, pytest, ruff, httpx for backend; React 19.2, Vite 6, TypeScript strict, React Router v7, Vitest, React Testing Library for frontend)

**Given** the project tree has been initialized
**When** I inspect the backend source layout
**Then** the following directory structure exists exactly as specified in the Architecture: `backend/src/todomad/{__init__.py, main.py, config.py, api/__init__.py, domain/{__init__.py, models.py, predicate.py, chips.py}, repository.py, auth.py, settings_store.py, migrations/{__init__.py, runner.py}}`
**And** the frontend source layout exists: `frontend/src/{main.tsx, App.tsx, api.ts, context.ts, views/, components/, styles/global.css}`

**Given** the scaffold is in place
**When** `auth.current_user()` is called from any context
**Then** it returns a hardcoded `User(id=1, name="self")` Pydantic model
**And** no other module reads user identity from any other source

**Given** the project is initialized
**When** `cd backend && uv run ruff check .` is run
**Then** the command exits with status 0
**And** `cd backend && uv run ruff format --check .` exits with status 0
**And** `cd frontend && npm run lint` exits with status 0

**Given** the project is initialized
**When** I run `cd backend && uv run pytest backend/tests/test_architecture.py`
**Then** the test file exists with at least three grep-style tests covering NFR-A1 (no `import sqlite3` outside `repository.py` or `migrations/`), NFR-A2 (no actionability/visibility logic outside `domain/predicate.py`), and NFR-A5 (no chip-text string literals outside `backend/src/todomad/domain/chips.py`)
**And** all three tests pass (vacuously, since there's no offending code yet)

**Given** the project is initialized
**When** `cd backend && uv run uvicorn todomad.main:app --reload --port 8000` is run
**Then** the FastAPI server starts and responds with 200 on `GET /docs` (OpenAPI auto-generated page)

**Given** the project is initialized
**When** `cd frontend && npm run dev` is run
**Then** the Vite dev server starts on port 5173 and serves the default Vite + React placeholder

**Given** the project is initialized
**When** I inspect the project root
**Then** `.gitignore` excludes `data/`, `.env`, `node_modules/`, `dist/`, `__pycache__/`, `.venv/`, `*.db`
**And** `.dockerignore` excludes `node_modules/`, `.venv/`, `data/`, `tests/`, `.git/`
**And** `backend/.env.example` exists documenting `TODOMAD_DB_PATH`, `TODOMAD_SETTINGS_PATH`, `TODOMAD_CORS_ORIGINS`

---

### Story 1.2: Schema, Migrations & Repository

As the builder,
I want a single source-of-truth repository module backed by SQLite migrations,
So that all task data access flows through one named seam (NFR-A1) and schema evolution is controlled by ordered, idempotent migration files.

**Acceptance Criteria:**

**Given** the project foundation from Story 1.1
**When** I inspect `backend/src/todomad/migrations/`
**Then** `0001_initial.sql` exists and creates the `tasks` table with columns `id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL DEFAULT 1, title TEXT NOT NULL, start_date TEXT, time_window TEXT, device TEXT NOT NULL DEFAULT 'any', completed INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL DEFAULT (datetime('now')), updated_at TEXT NOT NULL DEFAULT (datetime('now'))`
**And** the `idx_tasks_user` index on `tasks(user_id)` is created

**Given** a fresh SQLite database file
**When** `migrations/runner.apply_pending()` is called at app startup
**Then** it reads the current `PRAGMA user_version`, applies any unapplied numbered SQL files in order, and increments `PRAGMA user_version` to match
**And** running it a second time is a no-op (idempotent)

**Given** the migration runner has applied `0001_initial.sql`
**When** I inspect `backend/src/todomad/domain/models.py`
**Then** a Pydantic `Task` model exists with `model_config = ConfigDict(strict=True)`, fields `id: int | None`, `user_id: int`, `title: str`, `start_date: str | None`, `time_window: Literal["morning", "afternoon", "evening"] | None`, `device: Literal["phone", "desktop", "any"]`, `completed: bool`, `created_at: str`, `updated_at: str`
**And** a `Device` and `TimeWindow` type alias / enum is exported for reuse
**And** a `TIME_WINDOWS` constant exists mapping each window to its `(start_hour, end_hour)` tuple per FR15 (`morning=(6,12), afternoon=(12,18), evening=(18,23)`)

**Given** the schema is in place and the Task model exists
**When** I call `repository.list_tasks(user_id=1)`, `repository.create_task(user_id=1, title="x", start_date=None, time_window=None, device="any")`, `repository.update_task(user_id=1, task_id=N, **fields)`, `repository.set_completed(user_id=1, task_id=N, completed=True)`, `repository.delete_task(user_id=1, task_id=N)`
**Then** each function accepts and returns Pydantic `Task` models (no parallel "DB row" dataclasses)
**And** every function takes `user_id` as a parameter (it never reads `current_user()` itself)

**Given** the repository module is implemented
**When** I grep for `import sqlite3` and SQL keywords (`SELECT`, `INSERT`, `UPDATE`, `DELETE FROM`, `CREATE TABLE`) across `backend/src/todomad/`
**Then** the only matches outside `repository.py` are in `migrations/` SQL files
**And** the NFR-A1 grep test in `tests/test_architecture.py` continues to pass

**Given** the repository is implemented
**When** I run `uv run pytest backend/tests/test_repository.py`
**Then** tests exist for: create→read round-trip, update field round-trip, set_completed flips both directions, delete removes the row, list returns rows in id order, list filters by `user_id`
**And** all tests pass

**Given** the repository is implemented
**When** I run `uv run pytest backend/tests/test_migrations.py`
**Then** tests exist for: applying migrations on a fresh DB increments `user_version` correctly, applying again is a no-op, applying out-of-order is rejected
**And** all tests pass

**Given** the repository performs writes
**When** any state-changing operation runs
**Then** it executes inside a SQLite transaction (NFR-R3: transactional writes for any state-changing operation)

**Given** FR9 (no auto-archive, no auto-fail, no pressure-rollover of incomplete tasks)
**When** I inspect the codebase
**Then** `repository.list_tasks` returns all rows in the `tasks` table without time-based filtering (no `WHERE created_at > ...` or similar)
**And** there is no scheduled job, no app-startup pruning routine, no cron-like loop, and no auto-mutation of `completed` based on age anywhere in `backend/src/todomad/`
**And** a test in `test_repository.py` confirms that a task with a months-old `created_at` is still returned by `list_tasks` unchanged

---

### Story 1.3: Predicate & Chip Vocabulary (Test-First)

As the builder,
I want the actionability predicate and reason-chip vocabulary implemented test-first against the 7 brief acceptance scenarios,
So that the heart of the product — its filtering semantics — is provably correct before any API or FE code consumes it. Wrong predicate = silent product failure (PRD risk mitigation, non-negotiable acceptance gate).

**Acceptance Criteria:**

**Given** the Task model and TIME_WINDOWS constant from Story 1.2
**When** I inspect `backend/tests/test_predicate.py`
**Then** the file contains 7 pytest test cases covering the 7 acceptance scenarios from the product brief, written **before** any predicate implementation exists
**And** running the file at this point fails because `is_actionable` is not yet implemented

**Given** the test file exists
**When** I implement `is_actionable(task: Task, now: datetime, device: Device) -> bool` in `backend/src/todomad/domain/predicate.py`
**Then** the function uses logical AND across `start_date`, `time_window`, and `device` checks (FR11)
**And** all three context fields unset (or `device == "any"`) returns True (FR12)
**And** time_window uses inclusive-start, exclusive-end semantics — at `12:00:00` sharp, a `morning` task returns False (FR13)
**And** `now` and `device` are taken from arguments only — the function imports neither `datetime.now()` nor any device-detection module (FR14)

**Given** `is_actionable` is implemented
**When** `uv run pytest backend/tests/test_predicate.py` runs
**Then** all 7 acceptance scenarios pass
**And** the test for "task with all fields unset is always actionable" passes
**And** the test for "interval boundary `12:00:00` excludes `morning`" passes

**Given** the predicate is implemented
**When** I grep for actionability/visibility logic (`is_actionable`, `should_show`, `is_visible`, `predicate`) across `backend/src/todomad/`
**Then** the only matches are inside `domain/predicate.py` (and its test file)
**And** the NFR-A2 grep test in `tests/test_architecture.py` continues to pass

**Given** the predicate is in place
**When** I inspect `backend/src/todomad/domain/chips.py`
**Then** a `CHIP_TEMPLATES` constant exists mapping each suppression reason (`start_date`, `time_window`, `device`) to a callable that returns the chip text
**And** the chip text follows the V1 vocabulary: `f"starts {weekday}"` for start_date, `f"{window} only"` for time_window, `f"{device} only"` for device (FR25)
**And** a `compute_chip(task: Task, now: datetime, device: Device) -> str | None` function returns the first-failing condition's chip text using precedence `device > time_window > start_date` (FR26)
**And** `compute_chip` returns `None` when the task is actionable

**Given** chip vocabulary is implemented
**When** `uv run pytest backend/tests/test_chips.py` runs
**Then** tests exist for: each chip template renders the documented format, multi-condition precedence returns the device chip when both device and time_window fail, multi-condition precedence returns the time_window chip when both time_window and start_date fail, an actionable task returns None
**And** all tests pass

**Given** chip vocabulary is implemented
**When** I grep for chip text strings (the literal substrings `"only"`, `"starts "`, the window names as standalone display strings) across `backend/src/todomad/` excluding `domain/chips.py` and test files
**Then** zero matches are found
**And** the NFR-A5 grep test in `tests/test_architecture.py` continues to pass

---

### Story 1.4: Task CRUD API & List Endpoint with Predicate Annotation

As the builder,
I want a JSON-over-HTTP API exposing task CRUD plus a list endpoint that annotates every task with `is_actionable` and `reason_chip` based on client-supplied `now` and `device`,
So that the FE has a single round-trip path for both Now and Upcoming view rendering, and the API contract is the durable artifact future frontends will consume.

**Acceptance Criteria:**

**Given** the repository, predicate, and chips modules from Stories 1.2 and 1.3
**When** I inspect `backend/src/todomad/main.py`
**Then** the FastAPI app instance exists, applies migrations via `migrations.runner.apply_pending()` at startup, mounts `api/tasks.py` router under `/api`, and registers `CORSMiddleware` reading allowed origins from `TODOMAD_CORS_ORIGINS` env var (default `http://localhost:5173`)

**Given** the FastAPI app is running
**When** `POST /api/tasks` receives `{"title": "x", "start_date": null, "time_window": null, "device": "any"}`
**Then** it returns 200 with the created task as JSON including its assigned `id`
**And** the task is persisted (verifiable via subsequent `GET /api/tasks`)
**And** the route handler obtains user identity via `auth.current_user()` (NFR-A3) and never reads it from request data

**Given** a task with id 42 exists
**When** `PATCH /api/tasks/42` receives `{"completed": true}`
**Then** it returns 200 with the updated task and `completed: true`
**And** sending `PATCH /api/tasks/42` with `{"completed": false}` reverts it (FR3)
**And** sending `PATCH /api/tasks/42` with `{"title": "new", "time_window": "morning"}` updates both fields atomically (FR2)

**Given** a task with id 42 exists
**When** `DELETE /api/tasks/42` is called
**Then** it returns 204 No Content
**And** subsequent `GET /api/tasks` does not include task 42

**Given** several tasks exist with varied context fields
**When** `GET /api/tasks?now=2026-04-29T14:00:00&device=desktop` is called
**Then** it returns 200 with a JSON array
**And** every task object includes `is_actionable: bool` and `reason_chip: string | null`
**And** for actionable tasks, `reason_chip` is `null`
**And** for non-actionable tasks, `reason_chip` is the BE-computed chip text per FR25/FR26
**And** the response array contains all tasks (filtering happens client-side per FR22)

**Given** the list endpoint
**When** `GET /api/tasks` is called *without* `now` or `device` query parameters
**Then** FastAPI returns 422 with a Pydantic validation error
**And** the server never substitutes a default `now` or device value (FR14)

**Given** the list endpoint
**When** `GET /api/tasks?now=...&device=tablet` is called (invalid device)
**Then** FastAPI returns 422 with a validation error specifying valid values are `phone` or `desktop`

**Given** any API endpoint
**When** I inspect the route handler implementation
**Then** the handler imports nothing from `sqlite3` and executes no SQL strings
**And** it calls `repository.*` and `auth.current_user()` only

**Given** the API is implemented
**When** `uv run pytest backend/tests/test_api_tasks.py` runs
**Then** tests cover: POST creates and returns task, PATCH updates fields, PATCH toggles completed both directions, DELETE removes task, GET annotates `is_actionable` for an actionable task, GET annotates `reason_chip` for a device-suppressed task, GET requires `now` and `device` query params (422 without them), invalid `device` rejected
**And** all tests use FastAPI `TestClient` against an isolated tmp DB
**And** all tests pass

**Given** the JSON wire format
**When** I inspect any request or response payload in tests
**Then** all field names use `snake_case` (no camelCase keys)
**And** datetime values are ISO 8601 wall-clock strings without `Z` suffix or offset (FR28)

---

### Story 1.5: Now View with Task Capture, Edit, Complete & Delete

As the builder,
I want a working web frontend where I can capture tasks with three context fields and see only the actionable ones on the default Now view,
So that Journey 1 (the calm Tuesday) is fully realised end-to-end — the moment the empty Now view feels honest is the moment the product has landed.

**Acceptance Criteria:**

**Given** the API from Story 1.4 is running
**When** I inspect `frontend/src/api.ts`
**Then** a typed `Task` type exists matching the BE Pydantic shape (snake_case keys, `T | null` for optional fields)
**And** typed functions `fetchTasks(now, device)`, `createTask(payload)`, `updateTask(id, payload)`, `deleteTask(id)` exist
**And** all functions throw on non-2xx responses (FE error-handling contract)
**And** `api.ts` is the only frontend file that calls `fetch()`

**Given** the frontend is running
**When** I inspect `frontend/src/context.ts`
**Then** `computeNow(): string` returns the browser's local time as an ISO 8601 string without `Z` or offset (FR28)
**And** `computeDevice(): "phone" | "desktop"` resolves device class via UA hint + viewport-width threshold (FR29)
**And** `context.ts` is the single source of truth for `now` and `device` — no other module computes them

**Given** the React app is running
**When** I navigate to `/`
**Then** `App.tsx` mounts `<NowView />` as the default route via React Router
**And** an `<ErrorBoundary>` wraps the app at the root level

**Given** the Now view is rendered
**When** the component mounts
**Then** it fetches tasks via `api.fetchTasks(computeNow(), computeDevice())`
**And** displays a loading state while the request is in flight
**And** filters the response to tasks where `is_actionable === true` and renders them
**And** renders an honest empty state ("Nothing actionable right now.") when zero tasks are actionable — never falls back to all tasks (FR18)

**Given** the Now view is rendered with no tasks
**When** I open the `<TaskForm />` component (visible at the top of the view) and submit `{title: "Buy milk", start_date: null, time_window: "morning", device: "any"}`
**Then** the form posts to `POST /api/tasks` via `api.createTask`
**And** on success, the form resets and `fetchTasks` is re-invoked
**And** the new task either appears in the Now view (if actionable now) or doesn't (if suppressed) — and either is correct

**Given** an actionable task is rendered in the Now view
**When** I click the "complete" affordance on the `<TaskRow />`
**Then** `api.updateTask(id, {completed: true})` is called
**And** on success, `fetchTasks` is re-invoked
**And** the task disappears from the Now view (completed tasks are not actionable in the predicate's eyes — verified by FR-aligned filtering, not a special-case)
**And** the user does not navigate away from Now view (FR19)

**Given** a task is displayed in the Now view
**When** I click the "delete" affordance on `<TaskRow />` and confirm
**Then** `api.deleteTask(id)` is called
**And** the task disappears from the view

**Given** a task is displayed in the Now view
**When** I edit any field in the inline edit affordance and save
**Then** `api.updateTask(id, {field: value})` is called
**And** the view re-fetches and re-renders

**Given** the FE is running
**When** I grep for chip-text strings (`"only"`, `"starts "`, the window names as display strings) across `frontend/src/` excluding test files
**Then** zero matches are found in production code (NFR-A5; chip text never leaves the BE for FE rendering — and Now view doesn't render chips at all, that's Epic 2)

**Given** the FE has Vitest configured
**When** `cd frontend && npm test` runs
**Then** tests exist for `TaskForm` (submits with correct payload, resets on success), `TaskRow` (calls correct callbacks for complete/delete), `NowView` (renders honest empty state, filters by `is_actionable`), and `context.ts` (computeDevice handles phone/desktop UA strings)
**And** all tests pass

**Given** state updates
**When** any FE component updates state
**Then** updates are immutable (`setTasks([...tasks, newTask])`, never `tasks.push(...)`)
**And** after every mutation, the affected list is re-fetched (page-load refresh model, FR20 — no client-side cache reconciliation)

---

### Story 1.6: Containerization & Smoke Test

As the builder,
I want a single-container Docker deployment that bundles the built frontend with the FastAPI backend on one port,
So that I can `docker compose up` once and start the 7-day daily-use trial — the success criterion that determines whether todomad has actually landed.

**Acceptance Criteria:**

**Given** the project root
**When** I inspect `Dockerfile`
**Then** it is a multi-stage build with stage 1 `node:22-alpine` running `npm ci && npm run build` to produce `frontend/dist/`
**And** stage 2 `python:3.13-slim` runs `uv sync --frozen`, copies `backend/src/`, copies `frontend/dist/` from stage 1
**And** the runtime CMD is `["uvicorn", "todomad.main:app", "--host", "0.0.0.0", "--port", "8000"]`

**Given** the project root
**When** I inspect `docker-compose.yml`
**Then** it defines a single service that builds from `Dockerfile`, exposes port 8000, mounts `./data:/data`, and sets env vars `TODOMAD_DB_PATH=/data/todomad.db`, `TODOMAD_SETTINGS_PATH=/data/settings.json`, `TODOMAD_CORS_ORIGINS=` (empty in production since FE/BE share an origin)

**Given** the FastAPI app
**When** I inspect `backend/src/todomad/main.py`
**Then** `StaticFiles` is mounted to serve `frontend/dist/` at the root path, so navigating to `http://localhost:8000/` returns the built React app
**And** `/api/*` routes are mounted *before* the static files mount so they take precedence

**Given** the FastAPI app
**When** I inspect `backend/src/todomad/config.py`
**Then** environment variables `TODOMAD_DB_PATH`, `TODOMAD_SETTINGS_PATH`, and `TODOMAD_CORS_ORIGINS` are read with documented defaults (`./data/todomad.db`, `./data/settings.json`, `http://localhost:5173` respectively)
**And** `python-dotenv` loads `backend/.env` if present in dev

**Given** the project is built and running
**When** I run `docker compose up --build` from a clean checkout with no `./data/` directory
**Then** the container starts successfully
**And** the migration runner creates `./data/todomad.db` and applies `0001_initial.sql`
**And** `http://localhost:8000/` returns the React app

**Given** the container is running
**When** I open `http://localhost:8000/` in a browser, capture a task via the form, then run `docker compose down && docker compose up`
**Then** the task is still present in the Now view after restart (FR35 — tasks persist across restarts)

**Given** the container is running
**When** I run `curl http://localhost:8000/api/tasks?now=2026-04-29T14:00:00&device=desktop`
**Then** I receive a 200 JSON response with the persisted tasks, each carrying `is_actionable` + `reason_chip`

**Given** the project is fully wired
**When** I run the full backend test suite via `cd backend && uv run pytest`
**Then** all tests pass, including `test_architecture.py` (NFR-A1, A2, A5 grep tests still green after all of Epic 1's code lands)

---

## Epic 2: Upcoming View & Trust Chips — *Wednesday Trust Test*

Deliver the trust mechanic: every non-actionable task is visible in Upcoming with a reason chip explaining why it's hidden from Now. Anchored on Journey 2 from the PRD. Without this epic, suppression is indistinguishable from data loss and the user falls back to a system they can audit.

### Story 2.1: Upcoming View with Navigation, Day-Grouped Tasks & Reason Chips

As the user,
I want to navigate from the Now view to an Upcoming view that shows every task — actionable and non-actionable alike — grouped by day with a reason chip on every hidden row,
So that when I distrust the Now view, I can verify in under five seconds that no task has been silently dropped, and the chip restores my mental model of *why* each task is hidden.

**Acceptance Criteria:**

**Given** the React app from Story 1.5
**When** I inspect `frontend/src/App.tsx`
**Then** React Router defines two routes: `/` → `<NowView />` and `/upcoming` → `<UpcomingView />`
**And** the layout shell renders a navigation control (link or button) that toggles between the two routes from any state

**Given** I am on the Now view with some scroll position
**When** I navigate to `/upcoming` and then back to `/`
**Then** the Now view's component state and scroll position are preserved (no full unmount/remount that loses position) — verified by leaving the FormState mid-edit, navigating away, returning, and finding the form still has the in-progress text (FR21)

**Given** the API returns tasks with `is_actionable` and `reason_chip` fields per Story 1.4
**When** the Upcoming view mounts
**Then** it fetches tasks via `api.fetchTasks(computeNow(), computeDevice())`
**And** displays a loading state while the request is in flight
**And** renders all tasks, both actionable and non-actionable, in a single list (FR22)

**Given** the response contains tasks with varied `start_date` values (including null)
**When** Upcoming view renders
**Then** tasks are grouped by day, with day headings (e.g., `Wednesday, April 29`) above each group
**And** groups appear in chronological order from earliest start_date forward
**And** tasks with `start_date == null` are grouped under a "Anytime" or equivalent heading at the top (or per a UX choice noted in code, but consistently)
**And** within a day group, tasks render in a stable order (id-ascending acceptable for V1)

**Given** Upcoming view renders a task that is non-actionable
**When** I inspect the rendered row
**Then** a `<ReasonChip />` component is rendered alongside the task title
**And** `<ReasonChip />` accepts a `chip: string` prop and renders the BE-supplied text verbatim with no string transformation, conditional logic on text content, or hardcoded chip text literals
**And** the chip is visible at a glance (compact, lowercase, terminal — no full sentences)

**Given** Upcoming view renders a task that is actionable
**When** I inspect the rendered row
**Then** no `<ReasonChip />` is rendered (chip is null per Story 1.3 contract)

**Given** every non-actionable task in the response carries a `reason_chip` string per FR27 + Story 1.3
**When** I scan the rendered Upcoming view DOM
**Then** every non-actionable task row contains exactly one rendered chip
**And** there is zero "missing without explanation" state — a non-actionable task without a chip would be a defect (verifiable via a Vitest test that asserts every non-actionable mock task renders a chip)

**Given** the FE has reason chip rendering
**When** I grep across `frontend/src/` (excluding `*.test.tsx` files) for the literal substrings `"only"`, `"starts "`, and the standalone window names (`"morning"`, `"afternoon"`, `"evening"`) used as display text
**Then** zero matches are found in production code
**And** a `frontend/test/test_architecture.test.ts` (or equivalent Vitest test) enforces this grep check programmatically (NFR-A5 FE-side enforcement)

**Given** the components are implemented
**When** `cd frontend && npm test` runs
**Then** tests exist for: `<UpcomingView />` renders all mocked tasks (actionable and not), tasks are grouped by day correctly, chronological day ordering, every non-actionable task in mocked response renders a chip with the BE-supplied text, actionable tasks do not render a chip, navigation between `/` and `/upcoming` preserves component state, `<ReasonChip />` renders its prop verbatim with no literal text in the component
**And** all tests pass

**Given** the backend is running
**When** I open `http://localhost:8000/upcoming` in a browser with a mix of actionable and suppressed tasks in the database
**Then** all tasks are visible
**And** every suppressed task has a visible chip matching its first-failing condition per FR26 precedence
**And** Journey 2 from the PRD is reproducible end-to-end: I can suppress a task by setting `time_window=evening`, refresh Upcoming at 10am, see the chip `evening only`, and feel my distrust resolve

---

### Story 2.2: Infinite Scroll Across Forward Dates

As the user,
I want the Upcoming view to load forward dates progressively as I scroll,
So that I can browse Todoist-style through future days without an artificial cutoff and without an upfront performance cost from rendering everything.

**Acceptance Criteria:**

**Given** the Upcoming view from Story 2.1 renders tasks grouped by day
**When** I open Upcoming with tasks spanning many forward dates
**Then** an initial window of N days (e.g., today + 14 days, exact value documented in code) is rendered immediately
**And** tasks falling on dates past the initial window are not yet rendered
**And** the initial render completes within NFR-P2's perceptive performance bar

**Given** Upcoming view has rendered the initial window
**When** I scroll to within ~200px of the bottom of the rendered list
**Then** the next batch of forward dates is rendered (e.g., another 14 days)
**And** tasks falling on those dates appear in the appropriate day groups
**And** the scroll position is preserved during the load (no jarring reflow)

**Given** infinite scroll is implemented
**When** I scroll past every task in the database
**Then** the view stops loading new days at a sensible bound (e.g., when no further tasks exist within the next batch window) and shows a terminal "No more upcoming tasks" indicator
**And** continuing to scroll does not trigger additional fetches or renders

**Given** the API returns a single response per Story 1.4 (no pagination — load endpoint is one round-trip)
**When** infinite scroll loads a new batch of days
**Then** it operates entirely client-side on the already-fetched response (no additional `/api/tasks` requests for forward dates)
**And** the implementation does not break the page-load refresh model (FR20) — there is no client-side cache layer; the response is the single source of truth for that page load

**Given** Upcoming view has scrolled some way down
**When** I navigate away to Now view and back to Upcoming
**Then** scroll position is preserved per FR21 / Story 2.1's navigation contract
**And** the rendered window has not been reset

**Given** infinite scroll is implemented
**When** `cd frontend && npm test` runs
**Then** tests exist for: initial window renders the first N days only, scrolling near the bottom triggers another batch, scrolling past the last task renders the terminal indicator, no `/api/tasks` re-fetch occurs on scroll
**And** all tests pass

---

## Epic 3: Demo Affordance — *60-Second Convert*

Deliver the demo experience: a collapsible always-present panel lets the user override simulated `now` and device class to demonstrate suppression behaviour live. Anchored on Journey 3 from the PRD; promoted from Growth toward MVP-adjacent because the demo IS the product validation moment — if the demo doesn't land in 60 seconds, the product hasn't proven its core hypothesis.

### Story 3.1: Demo Controls — Collapsible Panel with Sim Now & Device Overrides

As the builder demonstrating todomad,
I want an always-visible-but-collapsed demo panel that lets me scrub the simulated `now` and device class without leaving the current view,
So that I can demonstrate suppression behaviour live to a peer in 60 seconds — capture three tasks, scrub time and device, watch the Now view change visibly — without resorting to dev tools or pre-baked passed start dates.

**Acceptance Criteria:**

**Given** the React app from Story 1.5 / Story 2.1
**When** I inspect `frontend/src/components/DemoControls.tsx`
**Then** the component is rendered in the layout shell (e.g., in `App.tsx`) so it appears on every route — both Now and Upcoming views (FR34)
**And** by default the panel renders only a compact toggle/header, not its controls (collapsed-by-default)
**And** the toggle has clear affordance ("Demo controls", a chevron icon, etc.) indicating it expands

**Given** the demo panel is collapsed
**When** I click the toggle
**Then** the panel expands in place, revealing:
  - a datetime input for simulated `now` (FR32)
  - a select/radio for simulated device (`phone` | `desktop`) (FR33)
  - a "Reset" or "Clear overrides" affordance
**And** the current route does not change — I remain on whichever view I was on (FR34)
**And** clicking the toggle again collapses the panel back to its compact form

**Given** the demo panel is expanded
**When** I set the simulated `now` to a specific datetime and the simulated device to `phone`
**Then** `context.computeNow()` returns the simulated value instead of the browser-local time
**And** `context.computeDevice()` returns `"phone"` instead of the auto-detected value
**And** the active view re-fetches via `api.fetchTasks(computeNow(), computeDevice())` and re-renders to reflect the new context

**Given** simulated overrides are set
**When** I clear them via the "Reset" affordance
**Then** `context.computeNow()` returns the browser's current local time again
**And** `context.computeDevice()` returns the UA + viewport-derived device class again
**And** the active view re-fetches and re-renders accordingly

**Given** simulated overrides are set
**When** I navigate from Now view to Upcoming view (or vice versa)
**Then** the overrides remain in effect across the navigation
**And** both views compute against the same overridden `now` + `device`

**Given** simulated overrides are set
**When** I refresh the page (full browser reload)
**Then** the overrides are cleared (V1 stance — overrides live in component/module state, not persisted to settings)
**And** the panel returns to its collapsed default state

**Given** the panel is rendered
**When** I inspect `frontend/src/context.ts`
**Then** it exposes a mechanism (e.g., `setNowOverride(value)`, `setDeviceOverride(value)`, `clearOverrides()`) that DemoControls calls
**And** `computeNow()` returns the override if set, otherwise the browser-local time
**And** `computeDevice()` returns the override if set, otherwise the auto-detected value
**And** `context.ts` remains the single source of truth for `now` and `device` — no other module bypasses it

**Given** the demo panel is implemented
**When** `cd frontend && npm test` runs
**Then** tests exist for: panel renders collapsed by default, clicking toggle expands and reveals controls, setting `now` override propagates to `computeNow()`, setting device override propagates to `computeDevice()`, "Reset" clears both overrides, navigating between routes preserves overrides, page refresh clears overrides
**And** all tests pass

**Given** the demo panel ships
**When** I run Journey 3 from the PRD end-to-end (capture three tasks with varied context fields, scrub `now` to a different time, scrub device to `phone`, watch Now view change visibly, then back to morning + desktop)
**Then** the demo is reproducible without dev tools, without pre-baked passed start dates, and the Now view reacts visibly to each scrub within ~500ms (NFR-P2)

---

## Epic 4: Settings, Device Override & Data Portability — *Growth Polish*

Deliver the Growth-tier features: persistent user settings (manual device override, custom device label) and one-click JSON export of all tasks. All stories in this epic are pre-committed drop-if-tight per the PRD risk strategy — if the timebox runs over, drop to the named fallbacks (auto-detect-only for device, default labels, no export) and ship Epic 1–3 cleanly.

### Story 4.1: Settings Persistence — Manual Device Override & Custom Label

As the user,
I want to manually override my auto-detected device class and assign a custom display label (e.g., "iPhone" instead of "phone"),
So that when UA + viewport heuristics get my device wrong, I can correct it once and have it stick across sessions, and the device shown in the UI matches how I think about my own hardware.

**Drop-if-tight fallback (per PRD):** ship auto-detect only (FR29 from Epic 1) and skip this story entirely. The product remains correct; it just lacks user-side correction.

**Acceptance Criteria:**

**Given** the project from Epic 1
**When** I inspect `backend/src/todomad/settings_store.py`
**Then** it owns all reads and writes of the settings JSON file at `TODOMAD_SETTINGS_PATH` (default `./data/settings.json` local, `/data/settings.json` in container)
**And** it implements atomic writes via temp-file + rename (NFR-R3 — server restart must not corrupt or lose persisted settings even mid-write)
**And** the settings shape is `{"device_override": "phone" | "desktop" | null, "device_label": string | null}`
**And** if the file is missing on first read, it returns the default shape `{"device_override": null, "device_label": null}` — no error
**And** `main.py` writes the default file eagerly at app startup if absent (resolves the "settings file lifecycle" minor gap from the architecture)

**Given** `settings_store.py` exists
**When** I inspect `backend/src/todomad/api/settings.py`
**Then** `GET /api/settings` returns the current settings JSON via `settings_store.read()`
**And** `PUT /api/settings` accepts the full settings shape, validates via Pydantic, and writes via `settings_store.write()`
**And** both routes call `auth.current_user()` (NFR-A3 — settings will eventually be user-scoped)

**Given** the API exists
**When** `uv run pytest backend/tests/test_api_settings.py` runs
**Then** tests cover: GET returns defaults when file is absent, PUT persists and subsequent GET returns the new values, PUT validates the shape (rejects invalid `device_override` values), atomic write does not leave a half-written file when interrupted (simulated)
**And** all tests pass

**Given** the API exists
**When** I inspect the frontend
**Then** a settings panel UI exists (e.g., a dedicated `/settings` route, OR a modal/drawer accessible from the layout shell — implementation choice, but reachable from any view)
**And** the panel renders two controls: a select for device override (`Auto` | `phone` | `desktop`) and a text input for custom device label
**And** changing either control calls `PUT /api/settings` via `api.ts`

**Given** I set `device_override` to `phone` via the settings panel
**When** any view (Now, Upcoming) re-fetches afterward
**Then** `context.computeDevice()` returns `"phone"` regardless of UA + viewport
**And** the predicate-filtered Now view reflects the override
**And** demo controls' device override (Story 3.1) takes precedence over settings device override when both are set, with a clear hierarchy documented in `context.ts`

**Given** I set `device_label` to `"iPhone"` via the settings panel
**When** the UI displays the current device anywhere (e.g., in the demo panel header, in the settings panel itself)
**Then** the label `"iPhone"` is shown instead of the canonical `"phone"`
**And** the predicate logic is unaffected — it still operates on the canonical `phone` | `desktop` value, not the label

**Given** I close the browser and re-open it the next day
**When** the app loads
**Then** my device override and custom label are still in effect (FR36 — settings persist across sessions)
**And** they survive a `docker compose down && docker compose up` restart (the `./data/settings.json` file is mounted)

**Given** the FE settings panel exists
**When** `cd frontend && npm test` runs
**Then** tests cover: panel renders with current settings loaded, changing device override calls PUT with the right payload, changing custom label calls PUT, settings panel reads from `/api/settings` on mount
**And** all tests pass

**Given** the settings storage is in place
**When** I grep for direct file I/O of `settings.json` across `backend/src/todomad/` excluding `settings_store.py`
**Then** zero matches are found (single-source-of-truth boundary preserved)

---

### Story 4.2: JSON Export of All Tasks

As the user,
I want to export all my tasks as a single JSON file with one click,
So that I have a self-managed backup that respects the "no backups by design" V1 stance (NFR-R1, NFR-R2) — data portability without data infrastructure.

**Drop-if-tight fallback (per PRD):** skip this story entirely. The user can `cp ./data/todomad.db` for a backup. Export is convenience, not correctness.

**Acceptance Criteria:**

**Given** the project from Epic 1
**When** I inspect `backend/src/todomad/api/export.py`
**Then** `GET /api/export` returns a JSON response containing all tasks for the current user
**And** the response shape is documented (e.g., `{"version": 1, "exported_at": "<ISO 8601>", "tasks": [<task objects>]}` — explicit version field anticipates V2 schema evolution)
**And** the endpoint reads tasks via `repository.list_tasks(current_user().id)` — no inline SQL (NFR-A1)
**And** the response sets `Content-Disposition: attachment; filename="todomad-export-<YYYY-MM-DD>.json"` so browsers prompt to download

**Given** the export endpoint exists
**When** `uv run pytest backend/tests/test_api_export.py` runs
**Then** tests cover: empty database exports `{"version": 1, "exported_at": ..., "tasks": []}`, multi-task database exports each task with all its fields, response sets the Content-Disposition header
**And** all tests pass

**Given** the API exists
**When** I inspect the frontend
**Then** an "Export tasks" button is reachable from the layout shell or settings panel (implementation choice)
**And** clicking it triggers a browser download of the JSON file via the browser's native download flow (not a custom modal)

**Given** I have captured 5 tasks across the past week
**When** I click "Export tasks"
**Then** my browser saves a JSON file with all 5 tasks, each carrying its full field set (id, title, start_date, time_window, device, completed, created_at, updated_at)
**And** opening the file in a text editor, the JSON is well-formed and readable

**Given** the export feature ships
**When** I review the V1 data-portability story
**Then** the JSON export endpoint is the only built-in data-portability tool (NFR-R2)
**And** the exported file is plaintext (NFR-S4 — JSON export inherits the V1 no-encryption stance)
**And** the exported shape is additive-friendly per NFR-A6 — V2 schema additions (e.g., `requires_focus` field) will appear as new optional keys without breaking the V1 export consumer contract

**Given** the export FE button exists
**When** `cd frontend && npm test` runs
**Then** a test exists verifying the button calls `/api/export` and triggers the browser download flow (mocked)
**And** the test passes

---
