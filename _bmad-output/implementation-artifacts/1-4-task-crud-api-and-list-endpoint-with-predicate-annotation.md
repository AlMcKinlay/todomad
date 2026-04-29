# Story 1.4: Task CRUD API & List Endpoint with Predicate Annotation

Status: done

## Story

As the builder,
I want a JSON-over-HTTP API exposing task CRUD plus a list endpoint that annotates every task with `is_actionable` and `reason_chip` based on client-supplied `now` and `device`,
so that the FE has a single round-trip path for both Now and Upcoming view rendering, and the API contract is the durable artifact future frontends will consume.

## Acceptance Criteria

1. **App startup wires the FastAPI surface.** `backend/src/todomad/main.py` builds a FastAPI app that:
   - Applies migrations via `migrations.runner.apply_pending(config.db_path())` exactly once at server startup (use a FastAPI **lifespan** context manager — *not* a top-level call — so importing `main` does not touch the disk; this matters for test isolation and the deferred lazy-init item flagged in Story 1.1).
   - Mounts the tasks router (`api.tasks.router`) on prefix `/api`.
   - Registers `CORSMiddleware` reading allowed origins from `config.cors_origins()` at app-construction time.
   - Exposes `GET /docs` (FastAPI default) returning the auto-generated OpenAPI page.

2. **`POST /api/tasks` creates and returns the task.** Body: `{"title": str, "start_date": str | null, "time_window": "morning"|"afternoon"|"evening"|null, "device": "phone"|"desktop"|"any"}`. Response: `200` with the created `Task` JSON including assigned integer `id`, `user_id`, `completed: false`, `created_at`, `updated_at`. Persistence is verifiable via a subsequent `GET /api/tasks`. The handler obtains `user_id` from `auth.current_user().id` (NFR-A3) and never reads it from request data.

3. **`PATCH /api/tasks/{id}` updates fields atomically.** Partial body — any subset of `{title, start_date, time_window, device, completed}` — applied in one call. `{"completed": true}` marks complete; `{"completed": false}` reverts (FR3). `{"title": "...", "time_window": "morning"}` updates both fields atomically (FR2). Response: `200` with the updated `Task`. Missing task → `404` with `{"detail": "..."}` (translate `repository.LookupError`). Empty body → `422` (no fields to update).

4. **`DELETE /api/tasks/{id}` returns 204 No Content.** No response body. Subsequent `GET /api/tasks` does not include the deleted task. Deleting a missing id is a no-op `204` (matches `repository.delete_task` idempotency contract — see Story 1.2 `test_delete_nonexistent_is_noop`).

5. **`GET /api/tasks?now={iso8601}&device={phone|desktop}` annotates every task.** Required query params: `now` (ISO 8601 wall-clock datetime, no `Z`, no offset, naive) and `device` (`phone` or `desktop` — **no `any`** at the request boundary; see Dev Notes). Response: `200` JSON array. Every element is the full task shape **plus** two additional fields: `is_actionable: bool` and `reason_chip: str | null`. For actionable tasks `reason_chip` is `null`; for non-actionable tasks it is the BE-computed chip text from `domain.chips.compute_chip` (FR25/FR26). The endpoint returns **all** tasks regardless of actionability — FE filters Now-view client-side per FR17/FR22.

6. **Query-param validation is strict.** `GET /api/tasks` without `now` → `422` with a Pydantic validation error mentioning the missing field. Without `device` → `422`. With `device=tablet` (or `device=any`) → `422` rejecting the invalid literal. With `now=2026-04-29T14:00:00Z` (tz-aware) or `now=2026-04-29T14:00:00+01:00` (offset) → `422`. The server NEVER substitutes a default `now` or `device` (FR14).

7. **POST/PATCH validate `start_date` as parseable ISO date.** Body field `start_date` accepts `null` or an ISO 8601 date string (`YYYY-MM-DD`). Garbage values like `""`, `"not-a-date"`, `"2026-13-01"` are rejected at the API boundary with `422` — they never reach the predicate path. (Resolves Story 1.3 deferred-work item: malformed `start_date` previously crashed the predicate via `date.fromisoformat`.)

8. **JSON wire format is snake_case, datetimes are wall-clock.** All field names on the wire use `snake_case` (no camelCase keys anywhere — request bodies, query params, response payloads). Datetime values in payloads (`now` query param, `created_at`/`updated_at` audit fields) are ISO 8601 strings without `Z` and without offset (FR28). Booleans are JSON `true`/`false`; nulls are JSON `null` (never `""`, never missing key for optional fields). Response shape uses **no envelope** — list endpoint returns `[...]`, single endpoints return `{...}`.

9. **NFR-A1 and NFR-A3 hold across the new code.** `api/tasks.py` imports nothing from `sqlite3`, executes no SQL strings, and contains no SQL keywords. It calls `repository.*` and `auth.current_user()` only. `tests/test_architecture.py::test_nfr_a1_no_sql_outside_repository`, `::test_nfr_a2_no_actionability_logic_outside_predicate`, `::test_nfr_a5_no_chip_text_outside_chips` all continue to pass (vacuously for A2/A5 in API code — those seams are upstream).

10. **`tests/test_api_tasks.py` covers the contract.** Backend integration tests using FastAPI `TestClient` against an isolated tmp DB. Coverage:
    - POST creates and returns task with assigned id, persisted on subsequent GET.
    - PATCH updates a single field; PATCH toggles `completed` both directions; PATCH atomic-multi-field update; PATCH missing-task → 404; PATCH empty body → 422.
    - DELETE returns 204; DELETE removes from subsequent GET; DELETE missing-task is no-op 204.
    - GET annotates `is_actionable=true, reason_chip=null` for an actionable task.
    - GET annotates `is_actionable=false, reason_chip="desktop only"` for a device-suppressed task (assert at least one explicit chip-text assertion to verify BE-computed text reaches the wire).
    - GET annotates `is_actionable=false, reason_chip="morning only"` for a window-suppressed task.
    - GET without `now` → 422; without `device` → 422; with `device="any"` → 422; with `device="tablet"` → 422; with tz-aware `now` → 422.
    - POST with malformed `start_date` (`""`, `"not-a-date"`) → 422; PATCH with same → 422.
    - All tests pass.

11. **Full pytest suite stays green; ruff clean.** `cd backend && uv run pytest -v` passes the full suite (3 architecture + 8 migrations + 14 repository + 11 predicate + 9 chips + this story's tests). `uv run ruff check .` exit 0; `uv run ruff format --check .` exit 0.

## Tasks / Subtasks

- [x] **Task 1: Add API-boundary models to `domain/models.py`** (AC: 2, 3, 5, 6, 7, 8)
  - [x] Add `RequestDevice = Literal["phone", "desktop"]` — narrower than `Device`, **no `"any"`** at the request boundary. The full `Device` (`phone|desktop|any`) is the *task* device; the *request* device is what the user is currently on, which is always concrete.
  - [x] Add `TaskCreate(BaseModel)` with `model_config = ConfigDict(strict=True, extra="forbid")`. Fields: `title: str`, `start_date: str | None = None`, `time_window: TimeWindow | None = None`, `device: Device = "any"`.
  - [x] Add `TaskUpdate(BaseModel)` with `model_config = ConfigDict(strict=True, extra="forbid")`. All fields optional with default `None` so PATCH bodies can omit any subset: `title: str | None = None`, `start_date: str | None = None`, `time_window: TimeWindow | None = None`, `device: Device | None = None`, `completed: bool | None = None`.
  - [x] Add `TaskResponse(Task)` subclass adding two fields: `is_actionable: bool` and `reason_chip: str | None`. Used as the list-endpoint response model. Inherit `model_config` from `Task`.
  - [x] Add a `field_validator("start_date")` (mode="after") on **both** `TaskCreate` and `TaskUpdate` that, when value is not `None`, attempts `date.fromisoformat(value)` and raises `ValueError` on failure. Pydantic converts `ValueError` into a 422 at the FastAPI boundary. (Closes Story 1.3 deferred-work: malformed `start_date` crashing the predicate.)
  - [x] On `TaskUpdate` add a `model_validator(mode="after")` that raises `ValueError("no fields to update")` if every field is `None`. Surfaces as 422.
  - [x] Verify Pydantic v2 syntax — `from pydantic import BaseModel, ConfigDict, field_validator, model_validator`. Use `@field_validator("start_date")` decorator with `@classmethod`.

- [x] **Task 2: Implement `api/tasks.py`** (AC: 2, 3, 4, 5, 6, 7, 9)
  - [x] Create file. Imports: `from datetime import datetime`, `from typing import Annotated`, `from fastapi import APIRouter, HTTPException, Query, Response, status`, `from todomad import auth, repository`, `from todomad.domain import predicate, chips`, `from todomad.domain.models import RequestDevice, Task, TaskCreate, TaskResponse, TaskUpdate`.
  - [x] **Do not import `sqlite3`. Do not write SQL strings. Do not write `def is_actionable|should_show|is_visible`. Do not write any chip-text string literal** (`"morning only"`, `"phone only"`, `"starts Mon"`, etc.). Architecture seam tests will fail otherwise.
  - [x] `router = APIRouter(prefix="/tasks", tags=["tasks"])`. Mounted at `/api` in `main.py` → effective paths `/api/tasks`, `/api/tasks/{task_id}`.
  - [x] **Naive-datetime guard for `now`:** define a small dependency `def _naive_now(now: datetime = Query(...)) -> datetime:` that raises `HTTPException(422, "now must be naive (no timezone)")` if `now.tzinfo is not None`. Use it via `Annotated[datetime, Depends(_naive_now)]` on the GET handler. Cleaner than scattering `assert` checks. (Closes Story 1.3 deferred-work: tz-aware `now` previously accepted silently.)
  - [x] `GET /tasks` handler signature: `def list_tasks(now: Annotated[datetime, Depends(_naive_now)], device: RequestDevice) -> list[TaskResponse]:`. Body:
    ```python
    user = auth.current_user()
    tasks = repository.list_tasks(user.id)
    return [
        TaskResponse(
            **t.model_dump(),
            is_actionable=predicate.is_actionable(t, now, device),
            reason_chip=chips.compute_chip(t, now, device),
        )
        for t in tasks
    ]
    ```
  - [x] `POST /tasks` handler signature: `def create_task(payload: TaskCreate) -> Task:`. Body:
    ```python
    user = auth.current_user()
    return repository.create_task(
        user_id=user.id,
        title=payload.title,
        start_date=payload.start_date,
        time_window=payload.time_window,
        device=payload.device,
    )
    ```
  - [x] `PATCH /tasks/{task_id}` handler signature: `def update_task(task_id: int, payload: TaskUpdate) -> Task:`. Body:
    ```python
    user = auth.current_user()
    fields = payload.model_dump(exclude_none=True)  # only fields the client sent
    try:
        return repository.update_task(user.id, task_id, **fields)
    except LookupError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(e))
    ```
    The `model_validator` on `TaskUpdate` already rejects all-None bodies before this point.
  - [x] `DELETE /tasks/{task_id}` handler signature: `def delete_task(task_id: int) -> Response:`. Body:
    ```python
    user = auth.current_user()
    repository.delete_task(user.id, task_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
    ```
    No response body. `repository.delete_task` is already a no-op on missing id; matches FR4.

- [x] **Task 3: Wire `main.py` with lifespan + router + CORS** (AC: 1)
  - [x] Replace existing `main.py`. Use FastAPI lifespan pattern:
    ```python
    from contextlib import asynccontextmanager
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware

    from todomad import config
    from todomad.api.tasks import router as tasks_router
    from todomad.migrations import runner

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        runner.apply_pending(config.db_path())
        yield

    app = FastAPI(title="todomad", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=config.cors_origins(),
                       allow_credentials=False,
                       allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
                       allow_headers=["Content-Type"])
    app.include_router(tasks_router, prefix="/api")
    ```
  - [x] **Why lifespan, not a top-level `runner.apply_pending(...)` call:** importing `main` should be a pure structural operation. Tests, IDE indexing, type checkers, and OpenAPI schema dumps all import `main` without wanting to touch disk. Lifespan defers migration application to actual server boot (`uvicorn main:app`). FastAPI TestClient triggers lifespan only inside `with TestClient(app) as client:`; for tests we use the bare `TestClient(app)` form (no `with`) so the conftest `db_path` fixture's pre-applied migrations are the only setup.
  - [x] Confirm `from todomad.api.tasks import router as tasks_router` works — the `api/__init__.py` is empty (and should stay empty; no re-exports) so the import path is the file path.

- [x] **Task 4: Write `tests/test_api_tasks.py`** (AC: 10, 11)
  - [x] Create file. Imports:
    ```python
    from datetime import datetime, timezone
    import pytest
    from fastapi.testclient import TestClient
    from todomad.main import app
    ```
  - [x] Add a `client` fixture that depends on `db_path` (so migrations and the env-var monkeypatch happen first):
    ```python
    @pytest.fixture
    def client(db_path):
        return TestClient(app)
    ```
    Use the bare `TestClient(app)` form — **no `with` block** — to skip lifespan startup. The `db_path` fixture already applied migrations; running them again via lifespan would be redundant and could fight with the env-var seam.
  - [x] Test list (each is a separate `def test_*` function — easier to read in pytest output than parametrize):
    - `test_post_creates_task`: POST `{"title": "buy milk", "start_date": null, "time_window": "morning", "device": "any"}` → 200, response has `id`, `user_id == 1`, `title == "buy milk"`, `completed is False`, `created_at` non-empty.
    - `test_post_persists_task`: POST then GET → the new task appears in the list (asserts persistence end-to-end).
    - `test_patch_updates_single_field`: POST a task, PATCH `{"title": "renamed"}` → 200, response title == "renamed", other fields unchanged.
    - `test_patch_atomic_multi_field`: POST, PATCH `{"title": "x", "time_window": "morning"}` → 200, both fields applied.
    - `test_patch_completed_toggles_both_directions`: POST, PATCH `{"completed": true}` → completed True; PATCH `{"completed": false}` → completed False.
    - `test_patch_missing_task_returns_404`: PATCH `/api/tasks/99999` `{"title": "x"}` → 404.
    - `test_patch_empty_body_returns_422`: PATCH `/api/tasks/{id}` `{}` → 422.
    - `test_patch_unknown_field_returns_422`: PATCH `{"foo": "bar"}` → 422 (Pydantic strict + `extra="forbid"`).
    - `test_delete_returns_204`: POST, DELETE → 204, response body empty.
    - `test_delete_removes_from_list`: POST, DELETE, GET → list does not contain that id.
    - `test_delete_missing_task_returns_204`: DELETE `/api/tasks/99999` → 204 (no-op idempotent contract from Story 1.2).
    - `test_get_requires_now_query_param`: GET `/api/tasks?device=desktop` → 422 mentioning `now`.
    - `test_get_requires_device_query_param`: GET `/api/tasks?now=2026-04-29T14:00:00` → 422 mentioning `device`.
    - `test_get_rejects_device_any`: GET `?now=2026-04-29T14:00:00&device=any` → 422.
    - `test_get_rejects_invalid_device`: GET `?...&device=tablet` → 422.
    - `test_get_rejects_tz_aware_now`: GET `?now=2026-04-29T14:00:00Z&device=desktop` → 422; also `?now=2026-04-29T14:00:00+01:00&device=desktop` → 422.
    - `test_get_annotates_actionable_task`: POST a no-constraints task; GET `?now=2026-04-29T14:00:00&device=desktop` → element has `is_actionable: True`, `reason_chip: None`.
    - `test_get_annotates_device_suppressed_task`: POST `{device: "phone", ...}`; GET `?now=...&device=desktop` → element has `is_actionable: False`, `reason_chip: "phone only"`. **Assert the literal chip string** — proves the BE-computed text reaches the wire.
    - `test_get_annotates_window_suppressed_task`: POST `{time_window: "morning", ...}`; GET `?now=2026-04-29T14:00:00&device=desktop` (afternoon) → `is_actionable: False`, `reason_chip: "morning only"`.
    - `test_get_returns_all_tasks_not_filtered`: POST one actionable + one suppressed; GET → list has 2 elements (FE filters; BE doesn't).
    - `test_post_rejects_malformed_start_date`: POST `{"title": "x", "start_date": "", ...}` → 422; also `{"start_date": "not-a-date", ...}` → 422; also `{"start_date": "2026-13-01"}` → 422 (invalid month).
    - `test_patch_rejects_malformed_start_date`: PATCH with `{"start_date": "garbage"}` → 422.
    - `test_post_rejects_invalid_time_window`: POST `{"title": "x", "time_window": "evening_late", ...}` → 422 (Pydantic Literal enforcement).
    - `test_post_rejects_invalid_task_device`: POST `{"title": "x", "device": "tablet", ...}` → 422.
    - `test_post_default_device_is_any`: POST without `device` field → 200, response has `device: "any"`.
  - [x] All tests use the `client` fixture (which uses `db_path` underneath). No mocks, real SQLite via tmp file, real predicate, real chips. End-to-end through FastAPI.

- [x] **Task 5: Verify NFR-A1 and architecture seam tests still green** (AC: 9)
  - [x] `cd backend && uv run pytest tests/test_architecture.py -v` → all 3 pass.
  - [x] If NFR-A1 fails, the only likely cause is a stray `import sqlite3` or SQL keyword in `api/tasks.py`. Remove it; the route handler should call `repository.*` only.

- [x] **Task 6: Final verification** (AC: 11)
  - [x] `cd backend && uv run pytest -v` → full suite green. Should be 45 (Story 1.3) + ~25 (this story) ≈ 70 tests. **Actual: 72 tests passed in 0.68s (45 baseline + 27 new).**
  - [x] `cd backend && uv run ruff check .` exit 0. Fix any lint issues.
  - [x] `cd backend && uv run ruff format --check .` exit 0. Run `uv run ruff format .` if drift exists. (Two new files reformatted; format check now clean.)
  - [x] Manual smoke (optional but recommended): `uv run uvicorn todomad.main:app --reload --port 8000`, then in another terminal:
    ```
    curl -X POST http://localhost:8000/api/tasks \
      -H 'Content-Type: application/json' \
      -d '{"title":"buy milk","time_window":"afternoon","device":"any"}'
    curl 'http://localhost:8000/api/tasks?now=2026-04-29T14:00:00&device=desktop'
    ```
    Confirm the second response has `is_actionable: true, reason_chip: null` for the new task. **Confirmed: GET response carried `"is_actionable":true,"reason_chip":null`. Missing-query-params and tz-aware-`now` smoke calls both returned 422.**
  - [x] Confirm `GET http://localhost:8000/docs` renders the OpenAPI schema with all four endpoints (proves FastAPI auto-doc works for free per Architecture). **Confirmed: `/docs` returned 200.**

## Dev Notes

### What this story is — and isn't

This is the API surface for tasks. It is the durable wire-format artifact future frontends consume — get it right and you never refactor it; get it wrong and FR-A6 (additive-only evolution) bites later. The list endpoint is the one round-trip path that both Now view (Story 1.5) and Upcoming view (Story 2.1) consume — so its response shape is load-bearing across the rest of the project.

This story does **not** implement settings, export, the FE, Docker, or the Now view. Those are 4.1, 4.2, 1.5, and 1.6 respectively. Don't reach for them.

### Three deferred items from Story 1.3 are owned by this story — close them

From `_bmad-output/implementation-artifacts/deferred-work.md` (lines 5–8), Story 1.3's review explicitly punted three boundary-validation issues to Story 1.4:

1. **Malformed `start_date` crashes the predicate.** `date.fromisoformat("")` raises `ValueError` from inside `predicate._start_date_passes`, which would 500 the entire list endpoint. Pydantic strict mode validates `str | None` *type* but not ISO-date *format*. The DB column has no CHECK constraint either. Fix: a `field_validator("start_date")` on both `TaskCreate` and `TaskUpdate` parses `date.fromisoformat` at the API boundary; bad rows are 422'd before they reach SQLite.
2. **Request-side `device="any"` mishandled.** The shared `Device = Literal["phone", "desktop", "any"]` was designed for the *task* attribute (a task can target any device). When passed as the *request* device, `_device_passes("desktop", "any")` returns `False` — the predicate hides desktop-only tasks from a "device-agnostic" caller, which is nonsensical. Fix: define `RequestDevice = Literal["phone", "desktop"]` (no `"any"`) and use it in the GET handler signature only. The task-side `Device` keeps `"any"`.
3. **`now: datetime` accepts tz-aware values silently.** FR28 places the burden on the caller, but a future contributor calling `datetime.utcnow()` (which returns a tz-aware value in 3.13+) would silently produce wrong day/window verdicts at boundaries. Fix: a small `_naive_now` dependency that 422s tz-aware datetimes at the API entry. Future stories' callers (FE in 1.5, demo controls in 3.1) are now contractually required to send naive ISO 8601 — matching FR28.

These three are not "nice to have" — they are open `[Defer]` review findings with this story explicitly named as the owner. Each must be closed by a passing test in `test_api_tasks.py`.

There is also a Story 1.1 deferred item, **`load_dotenv()` and `cors_origins()` evaluated at module import**, that breaks test isolation when integration tests need to override env. The lifespan pattern in Task 3 partially addresses this — migrations no longer fire at import — but `cors_origins()` is still evaluated when `main.py` builds the app. That's acceptable for now: tests use `TestClient` which bypasses CORS, so the CORS read-at-import is harmless. Only worry about `cors_origins()` lazification when a test actually needs to override origins (it doesn't here).

### Why `TaskResponse(Task)` instead of optional fields on `Task`

`Task` is the canonical DB-aligned model — every column maps to a field, every field maps to a column. Adding `is_actionable: bool | None` and `reason_chip: str | None` directly on `Task` means the repository return type silently grows two fields it doesn't populate, blurring the layering. `TaskResponse(Task)` preserves the layering cleanly: repository deals in `Task`, API response deals in `TaskResponse`. The list handler is the only place that does the upgrade:

```python
TaskResponse(**t.model_dump(), is_actionable=..., reason_chip=...)
```

The same `Task` shape continues to flow back from POST and PATCH (they don't annotate). Only the list endpoint annotates, and only `TaskResponse` carries the annotation fields.

### Why `extra="forbid"` on TaskCreate / TaskUpdate

Defense-in-depth. The repository `update_task` whitelist rejects unknown fields with `ValueError`, but that fires *after* the request reaches the route handler. With `extra="forbid"` on `TaskUpdate`, FastAPI 422's the request before any handler logic runs. Tighter contract, clearer error messages for FE, and cheap (one config flag).

### Naive-datetime guard — implementation choice

Three plausible implementations of "reject tz-aware `now`":

1. **Custom Pydantic type via `Annotated[datetime, AfterValidator(...)]`.** Cleanest declaratively, but the validator must be defined module-scoped and reused across handlers (only one handler needs it, so this is over-engineering).
2. **Plain `assert now.tzinfo is None` inside the handler body.** Simple, but produces a 500 not a 422, and `assert` can be stripped in production with `-O`. Don't.
3. **Small FastAPI `Depends(_naive_now)`.** Defines the validation as a separate function, raises `HTTPException(422)` cleanly. **This is what we want.** Self-contained, idiomatic, easy to test in isolation, returns the parsed datetime so the handler signature stays clean.

Pick (3). Sample:

```python
def _naive_now(now: datetime = Query(..., description="ISO 8601 wall-clock, no Z, no offset")) -> datetime:
    if now.tzinfo is not None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="now must be a naive datetime without timezone (FR28 wall-clock browser-local time)",
        )
    return now
```

FastAPI's automatic ISO 8601 → `datetime` parsing handles the wire-format conversion. The validator only deals with the post-parse `tzinfo` check.

Note: `datetime.fromisoformat("2026-04-29T14:00:00")` produces a naive datetime; `"2026-04-29T14:00:00Z"` and `"2026-04-29T14:00:00+01:00"` both produce tz-aware datetimes. So the test cases for AC 6 ("rejects tz-aware") naturally cover both forms.

### TestClient with-block vs bare — picking the right idiom

FastAPI `TestClient` is built on `httpx`. Two usage patterns:

```python
# A) bare — does NOT trigger lifespan startup/shutdown
client = TestClient(app)
client.get(...)

# B) with-block — DOES trigger lifespan
with TestClient(app) as client:
    client.get(...)
```

For this story, **use form (A)**. The `db_path` conftest fixture already runs `migrations.runner.apply_pending` against the tmp DB and monkey-patches `TODOMAD_DB_PATH` *before* yielding. If we used (B), the lifespan handler would re-apply migrations (idempotent, so OK) but it would re-read `config.db_path()` at startup-time. As long as the env-var monkeypatch is in scope (it is — the fixture is function-scoped), this works either way. (A) is simpler — no `with` indentation needed in every test.

### Repository contract reminders (from Story 1.2)

- `repository.update_task(user_id, task_id, **fields)` raises `LookupError` if the task doesn't exist or belongs to a different user. The route handler must translate to `HTTPException(404)`.
- `repository.update_task` raises `ValueError` if `**fields` is empty OR contains a key outside the whitelist (`title, start_date, time_window, device, completed`). With `TaskUpdate(extra="forbid")` + the empty-body validator, neither path should fire from a well-formed request — but if the dev forgets `extra="forbid"`, an unknown JSON key sneaks past Pydantic and into `update_task`, which then raises `ValueError`, which becomes a 500 (not 422). So `extra="forbid"` matters.
- `repository.delete_task(user_id, task_id)` is idempotent (no-op on missing id, no error). The DELETE handler can return 204 unconditionally.
- `repository.list_tasks(user_id)` returns rows in id order. The list endpoint preserves that order (FR no-op; FE sorts/groups in 2.1).

### `completed` filtering — still NOT in the predicate (per Story 1.3 dev notes)

`is_actionable` is the strict FR11 reading: AND of three context conditions, no `completed`. Story 1.3 deliberately did NOT add `completed` as a fourth condition. Story 1.4 should NOT add it at the API layer either — ship `completed` and `is_actionable` independently, let Story 1.5's NowView filter where `is_actionable === true && !completed`.

This is intentional: `is_actionable` answers "does *context* suppress this task?", while `completed` is a different axis (the user dispositioned it). Conflating them means you can't ask "show me completed tasks I'd otherwise be doing" in a future story without unwiring the predicate.

### File & directory layout

**New files:**
- `backend/src/todomad/api/tasks.py` — the router. ~80 lines.
- `backend/tests/test_api_tasks.py` — integration tests. ~25 test functions.

**Modified files:**
- `backend/src/todomad/main.py` — currently 21 lines, will grow to ~30 with lifespan + router include.
- `backend/src/todomad/domain/models.py` — currently 44 lines, adds `RequestDevice`, `TaskCreate`, `TaskUpdate`, `TaskResponse` (~30 more lines).

**No changes to:**
- `backend/src/todomad/repository.py` — already has all needed CRUD per Story 1.2.
- `backend/src/todomad/auth.py` — `current_user()` already returns the singleton.
- `backend/src/todomad/config.py` — `db_path()`/`cors_origins()` already lazy-evaluate per call.
- `backend/src/todomad/domain/predicate.py` and `chips.py` — Story 1.3 finished both.
- `backend/src/todomad/migrations/runner.py` and `0001_initial.sql` — Story 1.2 finished both.
- `backend/tests/conftest.py` — `db_path` fixture is sufficient; tests that want a TestClient construct one inline.

### Anti-patterns the dev agent will be tempted by — DON'T

- **Don't import `sqlite3` in `api/tasks.py`.** NFR-A1 grep test fails immediately. Use `repository.*` only.
- **Don't write SQL strings in the route handler.** `"SELECT ..."`, `"INSERT INTO ..."` etc. trigger the NFR-A1 regex. Even comments containing `SELECT` would (the regex is `re.IGNORECASE`).
- **Don't write chip-text literals.** `"morning only"`, `"phone only"`, `"starts Mon"` — trigger NFR-A5. Always use `chips.compute_chip(...)`. (No reason for the route handler to have these strings — but worth flagging because the test naturally produces such strings, and the test file is `tests/test_api_tasks.py` which is OUTSIDE `src/todomad/` and therefore exempt from the NFR-A5 grep test.)
- **Don't reach for `current_user()` from `repository.py`.** NFR-A3 says the route handler is the call site. `repository.list_tasks(auth.current_user().id)` not `repository.list_tasks()`.
- **Don't filter `completed` server-side in the list endpoint.** FE's job. Ship every task with its `is_actionable` flag and let the consumer decide.
- **Don't add CORS_ORIGINS lazification in this story** — it's flagged as a Story 1.1 deferred item, but the integration tests don't need it (TestClient bypasses CORS). Leave it for a future story that has the actual need.
- **Don't use `model_dump(exclude_unset=True)` in the PATCH handler.** Looks tempting (only forward fields the client sent) but `exclude_unset` works on initialization, and Pydantic v2's default-arg semantics mean `None`-valued fields show as "set" if the client sent `null`. Use `exclude_none=True` instead — explicit about intent: "fields the client wants to update have non-None values; null means they didn't include that field". (Caveat: this means a client sending `{"start_date": null}` to clear `start_date` won't propagate. That's an acceptable V1 limitation — `null` to clear isn't in the AC; if a story later needs it, switch to `exclude_unset` and have the client omit fields they don't want to change. Document this if you change pattern.)
- **Don't write `from __future__ import annotations`** (Story 1.1 review rejected it).
- **Don't add `frozen=True` to any model.** Pydantic strict mode is enough; freezing breaks `model_dump` flow.
- **Don't write `datetime.now()` or `datetime.utcnow()` anywhere in production code.** `now` is always caller-supplied per FR14. The tests can use `datetime(2026, 4, 29, 14, 0, 0)` literals to construct request payloads.
- **Don't try to apply migrations in the test fixture twice.** `db_path` already does it. Don't add a second `apply_pending` call inside `test_api_tasks.py`.
- **Don't use `with TestClient(app) as client` in tests** — this triggers lifespan, which re-runs `apply_pending`. The bare form skips it. (Either works given idempotency; bare form is simpler.)

### Testing standards

- pytest auto-discovers `test_*.py` under `backend/tests/`
- Run from `backend/` cwd (`pyproject.toml` sets `pythonpath = ["src"]`, `testpaths = ["tests"]`)
- The `db_path` fixture from `conftest.py` provisions a tmp SQLite + applies migrations + monkey-patches `TODOMAD_DB_PATH` env var. Build the test `client` fixture on top of it.
- Use raw `Task(...)` construction for direct repository assertions if needed; for API assertions, hit the endpoint and read the JSON.
- For datetime literals in URLs, use the bare ISO string — no timezone — `2026-04-29T14:00:00`. URL-encode the `:` if you want, but `httpx`/TestClient accepts unencoded colons in query strings.
- For weekday-sensitive tests (chip text "starts Wed"), use `2026-04-29` (Wednesday) as the pivot — same convention as Story 1.3's `test_chips.py`.
- Each test should produce a fresh DB (function-scoped `db_path` does this for free).

### Latest tech information

- **FastAPI 0.136.1**: `lifespan=` argument on `FastAPI(...)` is the modern pattern (replaces deprecated `@app.on_event("startup")`). `Annotated[T, Depends(...)]` and `Annotated[T, Query(...)]` are the canonical typing-based parameter patterns. `APIRouter(prefix="...")` is supported and composes with `app.include_router(router, prefix="...")` (the prefixes concatenate).
- **Pydantic v2 (`>=2.13.3`)**: `field_validator("field_name", mode="after")` runs *after* the standard Pydantic conversion (`str | None` → `str` or `None`). `model_validator(mode="after")` receives the constructed model instance — return `self` (or raise `ValueError`). `ConfigDict(strict=True, extra="forbid")` is the strict-mode incantation.
- **Pytest 9.x**: `TestClient` from `fastapi.testclient` requires the `httpx` dev dependency (already present in pyproject). Function-scoped fixtures rebuild between tests — perfect for isolated DBs.
- **Python 3.13 stdlib**: `datetime.fromisoformat("2026-04-29T14:00:00")` returns naive datetime. `datetime.fromisoformat("2026-04-29T14:00:00Z")` returns tz-aware (`tzinfo=timezone.utc`). `datetime.fromisoformat("2026-04-29T14:00:00+01:00")` returns tz-aware. So checking `tzinfo is None` reliably distinguishes naive from tz-aware regardless of which form the client sent.

### Previous story intelligence

**From Story 1.3 (predicate + chips):**
- Pure functions only. `is_actionable` and `compute_chip` import nothing besides stdlib + `domain.models`. The route handler imports them and applies them — never extends them.
- Three private pass-helpers (`_start_date_passes`, `_time_window_passes`, `_device_passes`) live in `predicate.py` and are imported by `chips.py`. The route handler does NOT need them — call `is_actionable(task, now, device)` and `compute_chip(task, now, device)` directly.
- `compute_chip` returns `None` for actionable tasks. Direct mapping to JSON `null` via FastAPI's automatic Pydantic serialization.
- Architecture seam tests (`test_architecture.py`) exempt files outside `src/todomad/` from the chip-text grep — so test files can assert literal chip strings (`"phone only"`, `"morning only"`) without violating NFR-A5.

**From Story 1.2 (repository):**
- `repository.update_task` whitelist + `update_task(...)` raise `ValueError` for unknown fields, raise `LookupError` for missing tasks. Route handler must translate `LookupError` → 404. Don't try to translate `ValueError` to 400 — `extra="forbid"` on `TaskUpdate` prevents it from firing in well-formed requests.
- `repository.delete_task` is idempotent — never raises. Always return 204.
- `repository.create_task(user_id, title, start_date, time_window, device)` is the exact signature. Pass keyword args from `TaskCreate.model_dump()` or unpack explicitly.

**From Story 1.1 (project init):**
- `from __future__ import annotations` was rejected. Don't reintroduce.
- ruff is the only formatter/linter. Run `uv run ruff check .` and `uv run ruff format --check .`.
- Test cwd is `backend/` (`pyproject.toml` config). Don't try to run pytest from project root.

### Project structure notes

- The `api/` package was scaffolded empty in Story 1.1. `api/__init__.py` should remain empty — direct imports from `api.tasks` are the pattern. Don't add re-exports.
- `domain/models.py` is a flat module — no package. `from todomad.domain.models import Task, TaskCreate, ...` is the import pattern. Don't split into multiple files.
- New tests go in `backend/tests/test_api_tasks.py` — one file per resource per Architecture line 705.
- No frontend changes. `frontend/src/api.ts` will consume this in Story 1.5.

### References

- [Epics: Story 1.4 acceptance criteria](_bmad-output/planning-artifacts/epics.md) — the original Given/When/Then ACs (epics.md:403–464)
- [PRD: FR1–FR4 Task CRUD, FR10–FR15 predicate, FR25–FR27 chips, FR28 wall-clock now](_bmad-output/planning-artifacts/prd.md)
- [Architecture: API & Communication Patterns — endpoint surface, request/response shapes](_bmad-output/planning-artifacts/architecture.md#api--communication-patterns) (architecture.md:265–290)
- [Architecture: Format Patterns — JSON shape, datetime, null handling, Pydantic strict mode](_bmad-output/planning-artifacts/architecture.md#format-patterns) (architecture.md:469–497)
- [Architecture: Enforcement Guidelines — NFR-A1, A3, A6 contributor rules](_bmad-output/planning-artifacts/architecture.md#enforcement-guidelines) (architecture.md:548–566)
- [Architecture: Pattern Examples — repository keeps SQL contained, JSON snake_case both directions](_bmad-output/planning-artifacts/architecture.md#pattern-examples) (architecture.md:570–646)
- [Architecture: Project Structure — `api/` per-resource files](_bmad-output/planning-artifacts/architecture.md#complete-project-directory-structure) (architecture.md:678–681, 700–710)
- [Architecture: Data flow — list-request lifecycle](_bmad-output/planning-artifacts/architecture.md#integration-points) (architecture.md:879–894)
- [Story 1.3 review findings — three deferred items owned by Story 1.4](_bmad-output/implementation-artifacts/deferred-work.md) (lines 5–8)
- [Story 1.3 implementation](_bmad-output/implementation-artifacts/1-3-predicate-and-chip-vocabulary-test-first.md) — `is_actionable` + `compute_chip` contracts and signatures
- [Story 1.2 implementation](_bmad-output/implementation-artifacts/1-2-schema-migrations-and-repository.md) — repository CRUD signatures + `LookupError`/`ValueError` semantics
- [Story 1.1 implementation](_bmad-output/implementation-artifacts/1-1-project-initialization-and-architecture-seam-tests.md) — architecture seam test logic; `api/` empty package convention
- [FastAPI lifespan docs](https://fastapi.tiangolo.com/advanced/events/) — modern startup/shutdown idiom replacing deprecated `@app.on_event`
- [Pydantic v2 validators](https://docs.pydantic.dev/2.13/concepts/validators/) — `field_validator`, `model_validator`, `mode="after"`

## Dev Agent Record

### Agent Model Used

claude-opus-4-7[1m]

### Debug Log References

- Models smoke (post-Task 1): `uv run python -c "from todomad.domain.models import TaskCreate, TaskUpdate, ..."` confirmed Pydantic constructs valid payloads, rejects malformed `start_date` (`""`, `"not-a-date"`, `"2026-13-01"`), rejects empty `TaskUpdate`, rejects `extra` keys.
- Router smoke (post-Task 2): `uv run python -c "from todomad.api.tasks import router; ..."` printed expected route table — `GET /tasks`, `POST /tasks`, `PATCH /tasks/{task_id}`, `DELETE /tasks/{task_id}`.
- Main wiring smoke (post-Task 3): `from todomad.main import app` listed `GET/POST /api/tasks`, `PATCH/DELETE /api/tasks/{task_id}` — confirms `/api` prefix concatenation works.
- API tests green (post-Task 4): `uv run pytest tests/test_api_tasks.py -v` → 27/27 in ~0.5s. One deprecation warning surfaced: `HTTP_422_UNPROCESSABLE_ENTITY` → `HTTP_422_UNPROCESSABLE_CONTENT`. Switched to the new constant; warning cleared.
- Architecture seams green (post-Task 5): `uv run pytest tests/test_architecture.py -v` → 3/3 (NFR-A1, A2, A5).
- Full suite (Task 6): `uv run pytest -v` → 72/72 in 0.71s. `uv run ruff format .` reformatted `api/tasks.py` and `test_api_tasks.py` (line-length nits); subsequent `ruff format --check .` and `ruff check .` both exit 0. Suite still 72/72 after format.
- Live server smoke (Task 6): `uv run uvicorn todomad.main:app --port 8765` → `/docs` returned 200; POST `{"title":"buy milk","time_window":"afternoon","device":"any"}` returned a created task with `id=1`; GET `?now=2026-04-29T14:00:00&device=desktop` returned `is_actionable:true, reason_chip:null` for the actionable task; GET without query params → 422; GET with `now=...Z` → 422.

### Completion Notes List

- **Three Story 1.3 deferred items closed.** All three are now backed by passing tests:
  1. Malformed `start_date` → `_validate_iso_date` shared helper called from `field_validator` on both `TaskCreate` and `TaskUpdate`. Tests `test_post_rejects_malformed_start_date` (covers `""`, `"not-a-date"`, `"2026-13-01"`) and `test_patch_rejects_malformed_start_date` confirm 422 at the API boundary.
  2. Request-side `device="any"` → new `RequestDevice = Literal["phone", "desktop"]` used in the GET handler signature only. Test `test_get_rejects_device_any` confirms 422.
  3. Tz-aware `now` → `_naive_now` FastAPI dependency raises 422 when `now.tzinfo is not None`. Tests `test_get_rejects_tz_aware_now_with_z_suffix` and `test_get_rejects_tz_aware_now_with_offset` confirm both forms.
- **Lifespan pattern works as specified.** `main.py` uses `@asynccontextmanager async def lifespan(...)` — importing `main` no longer applies migrations on disk. `db_path` conftest fixture pre-applies migrations to a tmp DB; bare `TestClient(app)` (no `with`) skips lifespan, so each test runs against the already-migrated tmp DB.
- **Task 1.3 deferred-work item updated:** the three items above can be marked closed in `_bmad-output/implementation-artifacts/deferred-work.md` during retro/review. The two remaining items from 1.3's deferred list (evening time-window cliff at 23:00–23:59; FR14 source-grep regex aliased-import evasion) are not owned by this story and remain deferred.
- **One incidental upgrade.** Switched `status.HTTP_422_UNPROCESSABLE_ENTITY` → `status.HTTP_422_UNPROCESSABLE_CONTENT` (RFC 9110 rename; FastAPI 0.136.1 supports the new constant; old name is deprecated and emitted DeprecationWarning during tests). Functional behaviour identical; warning eliminated.
- **`extra="forbid"` matters.** Without it, an unknown JSON key in a PATCH body (e.g. `{"foo": "bar"}`) would skate past Pydantic and reach `repository.update_task(**fields)`, which raises `ValueError` → 500 (not 422). Test `test_patch_unknown_field_returns_422` proves the API-boundary rejection.
- **`completed` is NOT in the predicate, NOT filtered server-side.** Per Story 1.3 dev notes and this story's "completed filtering" section: list endpoint ships every task with `is_actionable` + `completed` independently. Story 1.5's NowView filters where `is_actionable === true && !completed`. Conflating them would block future "show me what I'd otherwise be doing" features.
- **`exclude_none=True` semantics on PATCH.** `payload.model_dump(exclude_none=True)` forwards only fields the client gave a non-None value. This means a client sending `{"start_date": null}` to clear `start_date` will be silently filtered out — acceptable V1 limitation, not in scope for any current AC. Documented in story Anti-patterns; flagged for future stories that need null-clears.
- **No FE work touched.** Frontend `api.ts` will consume this surface in Story 1.5; no shared models, no codegen, no auto-conversion — the snake_case wire contract is the durable interop artifact.
- **Ruff format reformatted two new files.** `src/todomad/api/tasks.py` and `tests/test_api_tasks.py` — line-length nits (line-length=100 in `pyproject.toml`). Cosmetic only; behaviour unchanged.

### File List

**New files:**
- `backend/src/todomad/api/tasks.py`
- `backend/tests/test_api_tasks.py`

**Modified files:**
- `backend/src/todomad/main.py` (lifespan + router include + CORS reformat)
- `backend/src/todomad/domain/models.py` (added `RequestDevice`, `TaskCreate`, `TaskUpdate`, `TaskResponse`, shared `_validate_iso_date` helper, `field_validator`/`model_validator` imports)

### Change Log

- 2026-04-29: Implemented Story 1.4. Added API-boundary models in `domain/models.py` — `RequestDevice`, `TaskCreate`, `TaskUpdate`, `TaskResponse` with strict-mode + extra="forbid" config and `field_validator`/`model_validator` for ISO-date format and "at least one field" checks. Implemented `api/tasks.py` router with four handlers (POST/GET/PATCH/DELETE), naive-datetime guard via `_naive_now` Depends, list endpoint annotates each task with `is_actionable` + `reason_chip`. Wired `main.py` with FastAPI lifespan migration runner, tasks router under `/api`, CORSMiddleware. Wrote `tests/test_api_tasks.py` with 27 integration tests through FastAPI TestClient against tmp SQLite. Closed three Story 1.3 deferred-work items (malformed `start_date`, request-side `device="any"`, tz-aware `now`). Final: 72/72 pytest pass in 0.71s; ruff clean; manual smoke against `uvicorn` confirms `/docs`, POST→GET round-trip, `is_actionable`/`reason_chip` annotation, and 422 on missing/tz-aware query params.
- 2026-04-29: Code review pass. Resolved three patch findings: (1) title validation — added `_validate_title` helper (strip + non-empty + 500-char cap) wired to `TaskCreate` and `TaskUpdate` via `field_validator`; (2) bare-date `now` rejection — `_naive_now` now also inspects raw query string for a `T` separator, so `?now=2026-04-29` is 422'd; (3) `task_id: Annotated[int, Path(gt=0)]` on PATCH/DELETE handlers, distinguishing invalid input from missing resource. 12 new tests added; full suite 84/84 in 0.59s; ruff clean. Two findings deferred (`null`-clear semantics; predicate ValueError on legacy malformed rows) — recorded in `deferred-work.md`.
- 2026-04-29: Re-review pass. Resolved 5 follow-up patches: (1) title validator now also rejects titles consisting only of zero-width / control / format characters via `unicodedata.category` membership in `Cc/Cf/Mn/Zs/Zl/Zp`; (2) bare-date `now` guard switched from inverse `"T" not in raw` to explicit `_BARE_DATE` regex so lowercase-`t` and space-separator datetimes pass through; (3) `task_id` Path constraint now also has `le=2**63 - 1` upper bound, preventing OverflowError → raw 500 on huge integers; (4) `_validate_iso_date` now requires strict `YYYY-MM-DD` regex match, rejecting compact / ISO-week / ordinal forms that Python's relaxed parser accepted; (5) `test_post_persists_task` and `test_post_creates_task` strengthened to assert by id and validate `created_at`/`updated_at` against a strict wall-clock regex that enforces AC8's no-`Z`/no-offset constraint. 8 new tests added; full suite 92/92 in 0.69s; ruff clean.

### Review Findings

- [x] [Review][Patch] Title validation gap (empty / whitespace / unbounded length) — fixed: added shared `_validate_title` helper in `domain/models.py` (strips whitespace, rejects empty/whitespace-only, caps at 500 chars) wired into both `TaskCreate` and `TaskUpdate` via `field_validator("title", mode="after")`. New tests: `test_post_rejects_empty_title`, `test_post_rejects_whitespace_title`, `test_post_rejects_oversized_title`, `test_post_strips_title_whitespace`, `test_patch_rejects_empty_title`, `test_patch_rejects_whitespace_title`, `test_patch_strips_title_whitespace`. All pass.
- [x] [Review][Patch] Bare-date `now` query strings silently accepted — fixed: `_naive_now` now also takes `Request` and inspects the raw `now` query string for a `T` separator; date-only strings like `2026-04-29` are 422'd. Test `test_get_rejects_bare_date_now` confirms.
- [x] [Review][Patch] Path-param `task_id` accepts ≤0 integers [backend/src/todomad/api/tasks.py:81,95] — fixed: PATCH and DELETE handlers now type `task_id: Annotated[int, Path(gt=0)]`. New tests: `test_patch_rejects_zero_task_id`, `test_patch_rejects_negative_task_id`, `test_delete_rejects_zero_task_id`, `test_delete_rejects_negative_task_id`. All pass.

- [x] [Review][Defer] PATCH cannot clear nullable fields via `{"start_date": null}` [backend/src/todomad/api/tasks.py:74] — deferred, explicit V1 limitation per story Dev Notes.
- [x] [Review][Defer] Predicate `date.fromisoformat` raises on legacy malformed `start_date` rows [backend/src/todomad/domain/predicate.py:32] — deferred, defense-in-depth pre-existing concern.

#### Re-review pass (2026-04-29)

- [x] [Review][Patch] `_validate_title` accepted zero-width / control / format characters — fixed: rejection now also fires when every char of the stripped title falls in Unicode categories `Cc/Cf/Mn/Zs/Zl/Zp` (via `unicodedata.category`). New tests `test_post_rejects_zero_width_only_title`, `test_post_rejects_control_char_only_title`, plus a regression sanity check `test_post_accepts_unicode_title` (café/résumé/日本) to confirm legitimate non-ASCII still passes.
- [x] [Review][Patch] Bare-date `now` guard incorrectly rejected valid ISO 8601 alternatives [backend/src/todomad/api/tasks.py:48] — fixed: replaced inverse `"T" not in raw` heuristic with explicit `_BARE_DATE` regex (`r"\d{4}-\d{2}-\d{2}"`) that fullmatches only the bare-date form. Lowercase-`t` separator and RFC 3339 space-separator now correctly pass through. New test `test_get_accepts_lowercase_t_now`; existing `test_get_rejects_bare_date_now` still green.
- [x] [Review][Patch] `task_id` huge-integer overflow → raw 500 [backend/src/todomad/api/tasks.py:81,95] — fixed: PATCH and DELETE `task_id` now use `Annotated[int, Path(gt=0, le=2**63 - 1)]`, capping at SQLite's INT64 max. New tests `test_patch_rejects_overflow_task_id` and `test_delete_rejects_overflow_task_id` verify 422 (not 500) on `2**63`.
- [x] [Review][Patch] `_validate_iso_date` over-permissive vs AC7 [backend/src/todomad/domain/models.py:35] — fixed: prepended `_DATE_PATTERN.fullmatch(r"\d{4}-\d{2}-\d{2}")` check before `date.fromisoformat`. Compact `20260429`, ISO-week `2026-W18-3`, and ordinal `2026-119` are now rejected at the boundary. New tests `test_post_rejects_compact_iso_date`, `test_post_rejects_iso_week_date`.
- [x] [Review][Patch] Test assertions strengthened [backend/tests/test_api_tasks.py:69, 54] — `test_post_persists_task` now asserts the *posted id* appears in the GET list (not just any task with the same title); `test_post_creates_task` validates `created_at`/`updated_at` with a `_WALL_CLOCK_RE` helper that enforces AC8's no-`Z`, no-offset format.
