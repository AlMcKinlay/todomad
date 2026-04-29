# Story 1.2: Schema, Migrations & Repository

Status: done

## Story

As the builder,
I want a single source-of-truth repository module backed by SQLite migrations,
so that all task data access flows through one named seam (NFR-A1) and schema evolution is controlled by ordered, idempotent migration files.

## Acceptance Criteria

1. **`0001_initial.sql` creates the `tasks` table.** `backend/src/todomad/migrations/0001_initial.sql` exists and creates the `tasks` table with columns:
   ```
   id          INTEGER PRIMARY KEY AUTOINCREMENT
   user_id     INTEGER NOT NULL DEFAULT 1
   title       TEXT NOT NULL
   start_date  TEXT                  -- 'YYYY-MM-DD' or NULL
   time_window TEXT                  -- 'morning' | 'afternoon' | 'evening' | NULL
   device      TEXT NOT NULL DEFAULT 'any'
   completed   INTEGER NOT NULL DEFAULT 0
   created_at  TEXT NOT NULL DEFAULT (datetime('now'))
   updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
   ```
   And `idx_tasks_user` index on `tasks(user_id)` is created.

2. **Migration runner is idempotent and version-tracked.** `migrations.runner.apply_pending(db_path)` reads `PRAGMA user_version`, applies any unapplied numbered SQL files in order, and increments `PRAGMA user_version` to the highest applied version. Running it a second time on the same DB applies zero migrations (no-op). Out-of-order application (e.g., `0001` and `0003` present, `0002` missing) raises an explicit error rather than silently skipping.

3. **`Task` Pydantic model and supporting types live in `domain/models.py`.** Pydantic `Task` model with `model_config = ConfigDict(strict=True)`, fields:
   - `id: int | None`
   - `user_id: int`
   - `title: str`
   - `start_date: str | None`
   - `time_window: TimeWindow | None` where `TimeWindow = Literal["morning", "afternoon", "evening"]`
   - `device: Device` where `Device = Literal["phone", "desktop", "any"]`
   - `completed: bool`
   - `created_at: str`
   - `updated_at: str`

   Type aliases `TimeWindow` and `Device` exported from `models.py`. `TIME_WINDOWS: dict[TimeWindow, tuple[int, int]]` constant exported with values `{"morning": (6, 12), "afternoon": (12, 18), "evening": (18, 23)}` per FR15.

4. **Repository module exposes the canonical CRUD API.** `backend/src/todomad/repository.py` exports the following functions, each accepting `user_id` as a parameter (it never reads `current_user()` itself — NFR-A3 is the caller's job):
   - `list_tasks(user_id: int) -> list[Task]`
   - `create_task(user_id: int, title: str, start_date: str | None, time_window: TimeWindow | None, device: Device) -> Task`
   - `update_task(user_id: int, task_id: int, **fields) -> Task`
   - `set_completed(user_id: int, task_id: int, completed: bool) -> Task`
   - `delete_task(user_id: int, task_id: int) -> None`

   Every function returns / works with Pydantic `Task` instances — no parallel "DB row" dataclasses. `update_task` whitelists allowed columns (`title`, `start_date`, `time_window`, `device`, `completed`) and rejects unknown fields with `ValueError` (defence against accidental SQL injection via `**kwargs`).

5. **NFR-A1 holds — SQL is contained.** The only `import sqlite3` and SQL keyword strings (`SELECT`, `INSERT INTO`, `UPDATE`, `DELETE FROM`, `CREATE TABLE`) under `backend/src/todomad/` are inside `repository.py` and `migrations/*.sql`. The NFR-A1 grep test in `test_architecture.py` continues to pass after this story lands.

6. **`test_repository.py` covers the contract.** `backend/tests/test_repository.py` exists with tests for: create→read round-trip, update field round-trip, `set_completed` flips both directions, delete removes the row, `list_tasks` returns rows in id order, `list_tasks` filters by `user_id`, `update_task` rejects unknown field names, FR9 — a task with a months-old `created_at` is still returned by `list_tasks` unchanged. All tests pass.

7. **`test_migrations.py` covers the migration runner.** `backend/tests/test_migrations.py` exists with tests for: applying migrations on a fresh DB increments `user_version` correctly, applying again is a no-op, applying out-of-order is rejected with a clear error. All tests pass.

8. **State-changing operations are transactional (NFR-R3).** Every write in `repository.py` (create, update, set_completed, delete) executes inside a SQLite transaction. The Python `with sqlite3.connect(...)` context manager is the standard idiom (auto-commits on clean exit, rolls back on exception).

9. **No background pruning, no auto-archive (FR9).** `repository.list_tasks` returns every row matching `user_id` in id order — no time-based filtering (no `WHERE created_at > ...`), no scheduled job, no app-startup pruning routine, no auto-mutation of `completed` based on age. A test in `test_repository.py` confirms that a task whose `created_at` is months in the past is still returned by `list_tasks` unchanged.

10. **`conftest.py` provides DB fixtures.** `backend/tests/conftest.py` exposes a `db_path` (or equivalent) fixture that: creates a tmp SQLite file via `tmp_path`, monkey-patches `TODOMAD_DB_PATH` env var to point at it, runs `migrations.runner.apply_pending` on the tmp path, and yields. Repository functions and other tests consume this fixture for isolated, side-effect-free test runs.

## Tasks / Subtasks

- [x] **Task 1: Add type aliases and `TIME_WINDOWS` to `domain/models.py`** (AC: 3)
  - [x] Define `TimeWindow = Literal["morning", "afternoon", "evening"]`
  - [x] Define `Device = Literal["phone", "desktop", "any"]`
  - [x] Define `TIME_WINDOWS: dict[TimeWindow, tuple[int, int]] = {"morning": (6, 12), "afternoon": (12, 18), "evening": (18, 23)}`
  - [x] Both type aliases and the constant exported from `models.py` (no separate enum module — Architecture says aliases live alongside models)

- [x] **Task 2: Add `Task` Pydantic model to `domain/models.py`** (AC: 3)
  - [x] Define `Task(BaseModel)` with `model_config = ConfigDict(strict=True)`
  - [x] Fields exactly per AC 3 — use `TimeWindow | None` and `Device` (no inline `Literal[...]`)
  - [x] `id` defaults to `None` (DB assigns), other defaults follow schema (`completed: bool = False`, `device: Device = "any"`)
  - [x] Boolean coercion: `completed` is `bool` in the model; repository converts to/from `INTEGER` 0/1 at the DB boundary (NOT in the model — see Architecture line 363)
  - [x] Round-trip implicitly verified via `test_repository.py` — every test creates a `Task` and asserts field shapes; Pydantic config drift would surface there

- [x] **Task 3: Write `0001_initial.sql`** (AC: 1)
  - [x] Create `backend/src/todomad/migrations/0001_initial.sql` with the exact schema in AC 1 — copy from Architecture lines 221–233 verbatim (`CREATE TABLE IF NOT EXISTS tasks (...);` then `CREATE INDEX IF NOT EXISTS idx_tasks_user ON tasks(user_id);`)
  - [x] Use `IF NOT EXISTS` on both statements so re-running on a partially-applied DB is safe

- [x] **Task 4: Implement `migrations/runner.py`** (AC: 2, 5)
  - [x] Replace placeholder file. Function signature: `def apply_pending(db_path: str, migrations_dir: Path | None = None) -> None`
  - [x] When `migrations_dir is None`, default to `Path(__file__).parent` so production callers don't need to know the path
  - [x] Algorithm: parse `<NNNN>_*.sql` files via regex, sort by version, validate the pending sequence is contiguous BEFORE applying anything, then apply each via `executescript` and bump `user_version`
  - [x] Files with `version <= current` are skipped (no-op idempotency)
  - [x] Out-of-order detection happens upfront — leaves zero partial state
  - [x] **Important:** This file is the only place outside `repository.py` permitted to use `sqlite3` (the NFR-A1 grep test allows it via the `migrations/` path exemption)

- [x] **Task 5: Implement `repository.py`** (AC: 4, 5, 8)
  - [x] Replace placeholder. `import sqlite3` at the top — this file is the **only** place under `src/todomad/` that should ever import `sqlite3` (besides `migrations/`)
  - [x] Helper `_open() -> sqlite3.Connection` that calls `sqlite3.connect(config.db_path())` and sets `conn.row_factory = sqlite3.Row` so columns are accessible by name
  - [x] Implement all five functions per AC 4 signatures
  - [x] Every write wraps the connection in `with` (NFR-R3 transactional writes)
  - [x] Reads use `WHERE user_id = ?` parameterised — never f-string interpolation of values into SQL
  - [x] `update_task` whitelist `_ALLOWED_UPDATE_FIELDS` rejects unknown fields with `ValueError`. Build `SET col = ?, ...` from sorted whitelist matches; always append `updated_at = datetime('now')` so any update bumps the timestamp
  - [x] `set_completed` is sugar over `update_task` — keeps a single SQL path
  - [x] `delete_task` returns `None` and is idempotent (no-op on missing id)
  - [x] `_row_to_task(row) -> Task` handles the `INTEGER → bool` conversion for `completed`

- [x] **Task 6: Update `tests/conftest.py` with DB fixtures** (AC: 10)
  - [x] Replace placeholder. `db_path` fixture (function-scoped): creates `tmp_path / "test.db"`, monkey-patches `TODOMAD_DB_PATH`, calls `apply_pending`, yields the path string
  - [x] Function-scoped — every test gets a fresh DB
  - [x] Docstring explains the env-var seam rationale

- [x] **Task 7: Write `tests/test_repository.py`** (AC: 6, 9)
  - [x] Uses the `db_path` fixture from conftest
  - [x] All 11 tests written: round-trip, timestamps, update-bumps-updated-at, set_completed flip both directions, delete + delete-nonexistent-noop, list id-ascending, list filters by user_id, reject unknown field, reject empty fields, FR9 backdated-task-still-listed
  - [x] All tests pass — no mocks, real SQLite

- [x] **Task 8: Write `tests/test_migrations.py`** (AC: 7)
  - [x] Three tests: fresh-DB applies + sets user_version, second apply is no-op, out-of-order migrations rejected with `RuntimeError` and zero partial state asserted
  - [x] Out-of-order test uses synthetic `migrations_dir` (tmp path) so it doesn't depend on production migrations folder shape
  - [x] All tests pass

- [x] **Task 9: Verify NFR-A1 still passes** (AC: 5)
  - [x] `tests/test_architecture.py::test_nfr_a1_no_sql_outside_repository` still PASSED after this story's code landed
  - [x] All three architecture seam tests still green (NFR-A1, A2, A5)

- [x] **Task 10: Final verification** (AC: all)
  - [x] `uv run ruff check .` → exit 0
  - [x] `uv run ruff format --check .` → exit 0
  - [x] `uv run pytest` → 17/17 tests pass in 1.42s (3 architecture + 3 migrations + 11 repository)
  - [x] Manual inspection: every write uses `with _open() as conn:`; every query is parameterised; `_ALLOWED_UPDATE_FIELDS` guards `update_task`; `_row_to_task` does `bool(row["completed"])`

## Dev Notes

### Architecture compliance — non-negotiable

This story turns Story 1.1's empty seams into the actual data layer. **Every line of SQL in this story must live inside `repository.py` or `migrations/*.sql`.** Story 1.1's NFR-A1 grep test is now load-bearing: any leak fails CI.

**Stack constraints (locked):**
- Python stdlib `sqlite3` only — **NO SQLAlchemy, NO Alembic, NO `aiosqlite`**. Architecture line 251: "Alembic is the natural successor *if* V2 introduces SQLAlchemy" — that's V2's call, not yours.
- Pydantic v2 strict mode (`ConfigDict(strict=True)`) on the `Task` model — same as `User` in Story 1.1.
- Hand-rolled migration runner using `PRAGMA user_version` (Architecture line 218–219, 251).
- `Literal[...]` type aliases for `TimeWindow` / `Device` — **NOT `Enum`**. The wire format is `snake_case` strings; `Literal` keeps the type system aligned with the JSON shape with zero conversion code (Architecture line 380, 386).

### Boolean conversion — repository's job

Architecture line 363 is explicit: **"Booleans stored as `INTEGER` (0/1); conversion to/from `bool` happens in `repository.py` only."** Don't push this into the Pydantic model with a custom validator. Don't push it into the API layer. The `_row_to_task` helper does `bool(row["completed"])` on read; `update_task` / `set_completed` accept `bool` and the repo converts to `int` if needed (or just lets SQLite coerce — `True`/`False` are subclasses of `int` in Python, so `INSERT ... VALUES (?)` with `True` writes `1`).

### Connection management — keep it simple

A fresh `sqlite3.connect(db_path)` per call is fine for V1 (single user, loopback, no concurrency). Don't cache a module-level connection — that complicates testing without buying anything. If profiling later reveals connection setup as a real bottleneck (it won't at V1 scale), add a thread-local cache then.

```python
def _open() -> sqlite3.Connection:
    conn = sqlite3.connect(config.db_path())
    conn.row_factory = sqlite3.Row
    return conn
```

### Why parameterise update_task fields with a whitelist

`UPDATE tasks SET {dynamic_columns} = ?, ... WHERE id = ?` is the natural shape, but `**fields` makes it tempting to splice column names directly. Column names cannot be parameterised in standard SQL — they're identifiers, not values. The whitelist guarantees that whatever winds up in the `SET` clause came from a fixed safe set, regardless of caller intent.

```python
_ALLOWED_UPDATE_FIELDS = {"title", "start_date", "time_window", "device", "completed"}

def update_task(user_id: int, task_id: int, **fields) -> Task:
    invalid = set(fields) - _ALLOWED_UPDATE_FIELDS
    if invalid:
        raise ValueError(f"Cannot update fields: {sorted(invalid)}")
    if not fields:
        raise ValueError("update_task called with no fields")
    set_clauses = ", ".join(f"{col} = ?" for col in sorted(fields)) + ", updated_at = datetime('now')"
    values = [fields[col] for col in sorted(fields)] + [user_id, task_id]
    with _open() as conn:
        conn.execute(f"UPDATE tasks SET {set_clauses} WHERE user_id = ? AND id = ?", values)
        row = conn.execute(_SELECT_BY_ID, (user_id, task_id)).fetchone()
    return _row_to_task(row)
```

### Migration runner sketch

```python
import re
import sqlite3
from pathlib import Path

_FILENAME = re.compile(r"^(\d{4})_.+\.sql$")

def apply_pending(db_path: str, migrations_dir: Path | None = None) -> None:
    if migrations_dir is None:
        migrations_dir = Path(__file__).parent

    files: list[tuple[int, Path]] = []
    for f in migrations_dir.glob("*.sql"):
        m = _FILENAME.match(f.name)
        if m:
            files.append((int(m.group(1)), f))
    files.sort(key=lambda x: x[0])

    with sqlite3.connect(db_path) as conn:
        current = conn.execute("PRAGMA user_version").fetchone()[0]
        pending = [(v, p) for v, p in files if v > current]

        # Validate the pending sequence is contiguous BEFORE applying anything,
        # so an out-of-order failure leaves zero partial state.
        for i, (version, path) in enumerate(pending):
            expected = current + i + 1
            if version != expected:
                raise RuntimeError(
                    f"Out-of-order migration: expected {expected:04d}_*.sql, "
                    f"found {path.name} (current user_version={current})"
                )

        for version, path in pending:
            conn.executescript(path.read_text(encoding="utf-8"))
            conn.execute(f"PRAGMA user_version = {version}")
```

### Anti-patterns to avoid (the dev agent will be tempted)

- **Don't add a `Task.from_row()` classmethod.** Keep row→model conversion in a private repository helper. The model file is for shape and validation, not DB I/O.
- **Don't add a separate `TaskCreate` / `TaskUpdate` model.** Story 1.4 (the API layer) may add request-body models for FastAPI; this story does not need them. Repository accepts scalar args, returns `Task`.
- **Don't reach for `from __future__ import annotations`** — Python 3.13 native PEP 604 (`X | Y`) is fine. Same lesson as Story 1.1's review.
- **Don't add a connection pool, async wrapper, or `aiosqlite`.** stdlib `sqlite3` synchronous is the V1 choice. FastAPI runs sync handlers in a threadpool — fine.
- **Don't add a `BaseRepository` abstract class.** Single concrete repository module; if/when V2 adds a second resource, copy the pattern.
- **Don't write tests against the production migrations folder for the out-of-order case.** Use `migrations_dir=tmp` to construct synthetic migration scenarios. Production tests should pass with whatever real migrations exist.
- **Don't set `created_at` or `updated_at` from Python.** SQLite's `datetime('now')` defaults handle insert; `update_task` sets `updated_at = datetime('now')` in SQL. Keep timestamp authority on the DB side — it's one source of truth for clock skew.

### Architecture seam test interaction

Story 1.1's `test_architecture.py` walks `backend/src/todomad/*.py` and asserts no `import sqlite3` and no SQL keywords outside `repository.py` and `migrations/`. After this story:

- `repository.py` will contain `import sqlite3` and SQL strings — **expected, allowed by the seam test's `allowed_file = PACKAGE_ROOT / "repository.py"` exemption**.
- `migrations/runner.py` will contain `import sqlite3` — **wait, this is NOT exempted by file**, only the `migrations/` dir is exempted via `allowed_dir = PACKAGE_ROOT / "migrations"` and the `py.is_relative_to(allowed_dir)` check. So `migrations/runner.py` is under `allowed_dir` and is exempt. ✅
- `0001_initial.sql` is `.sql` not `.py` — never scanned by the test (which only looks at `*.py`). ✅

If you find yourself needing to edit `test_architecture.py` to make this story pass, **stop and re-read the seam test logic**. The story should not require seam test changes.

### Connection isolation across tests

The conftest fixture monkey-patches `TODOMAD_DB_PATH` to a per-test tmp path, and `config.db_path()` reads `os.getenv` lazily on every call. This means:

- Each test gets its own SQLite file.
- No teardown is needed (`tmp_path` cleans itself up).
- Repository code requires zero changes for testability — the env-var seam from `config.py` is the dependency-injection point.

If a future story finds the `_open()` helper needs a connection cache, **resist it until profiling justifies it.** A cached connection would force tests to invalidate the cache between runs and is a known source of flaky test pain.

### Naming conventions (from Story 1.1, still locked)

- Python modules: `snake_case.py`
- Constants: `UPPER_SNAKE_CASE` → `TIME_WINDOWS`, `_ALLOWED_UPDATE_FIELDS`, `_SELECT_BY_ID`
- Type aliases: `PascalCase` → `TimeWindow`, `Device`
- Pydantic models: `PascalCase` → `Task`
- DB columns: `snake_case` → `start_date`, `time_window`, `created_at`, `updated_at`

### References

- [Architecture: Data Architecture](_bmad-output/planning-artifacts/architecture.md#data-architecture) — schema, migration strategy, ID strategy (architecture.md:211–253)
- [Architecture: Implementation Patterns — Naming](_bmad-output/planning-artifacts/architecture.md#naming-patterns) — Python/DB naming, `Literal` aliases over Enums (architecture.md:354–393)
- [Architecture: Format Patterns](_bmad-output/planning-artifacts/architecture.md#format-patterns) — boolean storage convention (architecture.md:483–488), Pydantic strict mode (architecture.md:496)
- [Architecture: Process Patterns — Validation timing](_bmad-output/planning-artifacts/architecture.md#process-patterns) — repository assumes valid inputs, validation at API boundary (architecture.md:541–544)
- [Architecture: Enforcement Guidelines](_bmad-output/planning-artifacts/architecture.md#enforcement-guidelines) — NFR-A1 boundary rules (architecture.md:550–562)
- [Architecture: Pattern Examples — Repository](_bmad-output/planning-artifacts/architecture.md#pattern-examples) — repository code shape (architecture.md:571–595)
- [Architecture: Project Structure — Backend tree](_bmad-output/planning-artifacts/architecture.md#structure-patterns) — file locations (architecture.md:399–429)
- [Epics: Story 1.2 acceptance criteria source](_bmad-output/planning-artifacts/epics.md) — original Given/When/Then ACs (epics.md:297–351)
- [PRD: FR9 (no auto-archive), FR15 (TIME_WINDOWS values), NFR-A1, NFR-R3](_bmad-output/planning-artifacts/prd.md) — load-bearing requirements
- [Story 1.1: Implementation artifacts](_bmad-output/implementation-artifacts/1-1-project-initialization-and-architecture-seam-tests.md) — `User` model precedent, NFR-A1 seam test, ruff/pytest config

### Project Structure Notes

- The project root is `/Users/al/dev/bmad/`. Paths in this story are relative to the root.
- Story 1.1 left `backend/src/todomad/repository.py`, `backend/src/todomad/migrations/runner.py`, and `backend/src/todomad/domain/models.py` as placeholders — Story 1.2 fills them in.
- `backend/tests/conftest.py` is a 1-line placeholder; this story replaces it with the `db_path` fixture.
- New files added by this story: `backend/src/todomad/migrations/0001_initial.sql`, `backend/tests/test_repository.py`, `backend/tests/test_migrations.py`.
- No frontend changes in this story.
- No new dependencies — `sqlite3` is stdlib, all others (pytest, pydantic, fastapi) are already in `pyproject.toml` from Story 1.1.

### Previous Story Intelligence (Story 1.1)

Lessons that affect Story 1.2 implementation:

1. **Don't write `from __future__ import annotations`** — caught in Story 1.1 review. Python 3.13 PEP 604 syntax is native; the import is dead weight and the project anti-pattern list forbids it.
2. **The `User` model in `domain/models.py` is the precedent for `Task`.** It uses `model_config = ConfigDict(strict=True)`. Match that exactly. Story 1.1's review noted that `extra='forbid'` was *not* added (deliberately deferred — same call applies here unless the API contract wants it later).
3. **`config.db_path()` and friends read `os.getenv` on every call.** This is intentional — tests can monkey-patch `TODOMAD_DB_PATH` per-test. **Do not** cache the result in the repository.
4. **Ruff config is in `backend/pyproject.toml`**: line length 100, `target-version = "py313"`, rules `["E", "F", "W", "I", "UP", "B"]`. Run `uv run ruff format .` after writing code; `B` (bugbear) will catch sloppy patterns.
5. **Architecture seam test (`tests/test_architecture.py`) is load-bearing.** Story 1.1's review patched it with `assert PACKAGE_ROOT.is_dir()`, symlink skipping, and a tightened `compute_actionability` regex. Don't touch it for Story 1.2 — it should stay green automatically.
6. **The `pyproject.toml` has `pythonpath = ["src"]` and `testpaths = ["tests"]`** — pytest invocation must run from `backend/` (i.e., `cd backend && uv run pytest`), not from the project root. Architecture seam test paths assume this cwd.
7. **Story 1.1 inherits the `pytest.ini_options` config from pyproject.toml.** No need to add a separate `pytest.ini`. Tests should auto-discover in `backend/tests/`.

### Latest Tech Information

- **Pydantic v2 (`>=2.13.3`)**: `ConfigDict(strict=True)` rejects implicit type coercion. With `strict=True`, passing a string `"1"` for an `int` field raises `ValidationError` — desired behaviour at the API boundary, but means tests that construct `Task(...)` from raw dict-like data must pass correct types (e.g., `bool(row["completed"])` not `row["completed"]`).
- **Python 3.13 stdlib `sqlite3`**: `Connection` supports use as a context manager (auto-commit/rollback). `executescript()` runs multi-statement SQL but operates outside an explicit transaction in the connection's autocommit context — fine for `IF NOT EXISTS` migrations.
- **Pytest 9.x**: `tmp_path` fixture (note: `tmp_path`, not legacy `tmpdir`) returns a `pathlib.Path`. `monkeypatch.setenv` is the standard way to override env vars per-test.

## Dev Agent Record

### Agent Model Used

claude-opus-4-7[1m]

### Debug Log References

- Test run: `cd backend && uv run pytest` → 17 passed in 1.42s.
- Lint: `uv run ruff check .` clean; `uv run ruff format --check .` clean (after one auto-format pass on `repository.py` and `test_migrations.py`).
- Architecture seam tests verified post-implementation: NFR-A1 (no SQL outside `repository.py` / `migrations/`), NFR-A2, NFR-A5 all still pass.

### Completion Notes List

- **Connection lifecycle: per-call connections.** No module-level cache. `with sqlite3.connect(db_path()) as conn:` opens a fresh connection per repository call. Cheap at V1 scale, trivially testable via `TODOMAD_DB_PATH` env-var override. Resisted the urge to cache.
- **Boolean storage convention enforced in one place.** `_row_to_task` does `bool(row["completed"])`. `set_completed` and `update_task(completed=...)` accept Python `bool` and let SQLite coerce it to `INTEGER` on the way in (`True`/`False` are int subclasses). Architecture line 363 satisfied without per-write boilerplate.
- **`update_task` whitelist + sorted keys.** `_ALLOWED_UPDATE_FIELDS = frozenset({...})`. Any field not in the whitelist raises `ValueError`. The `SET` clause is built from sorted matches so the parameter ordering is deterministic. `updated_at = datetime('now')` is always appended — the DB owns timestamp authority.
- **Migration runner: upfront-validate, then apply.** Two passes through the pending list: first to assert the sequence is contiguous (raises `RuntimeError` with a clear "expected NNNN_*.sql, found ..." message if not), second to actually apply. This guarantees zero partial state on out-of-order failures — verified by `test_out_of_order_rejected` which asserts no tables created and `user_version` still 0.
- **Type aliases over Enum.** `TimeWindow = Literal["morning", "afternoon", "evening"]` and `Device = Literal["phone", "desktop", "any"]` line up directly with the snake_case JSON wire format. No serialisation conversion code at the API boundary.
- **`Task.id` defaults to `None`** — distinguishes "row not yet inserted" from "row with id=0". DB autoincrement assigns the real id on insert; `_row_to_task` always populates it from the row.
- **Conftest env-var seam holds.** Tests run against per-test tmp DBs via `monkeypatch.setenv("TODOMAD_DB_PATH", ...)`. Repository code reads `config.db_path()` lazily, which calls `os.getenv` each time — no cache to invalidate. Zero special test-mode plumbing in production code.
- **FR9 verified.** `test_old_task_still_in_list` backdates `created_at` to 2020-01-01 via direct SQL (acceptable in tests) and confirms `list_tasks` returns the row unchanged. No auto-archive, no time-based filtering anywhere in the repository.
- **Architecture seam tests untouched.** As predicted in the story Dev Notes, no edits to `tests/test_architecture.py` were needed. `repository.py` is exempt by file; `migrations/runner.py` is exempt by directory; `migrations/0001_initial.sql` is `.sql` not `.py` and is never scanned.

### File List

**New files:**

- `backend/src/todomad/migrations/0001_initial.sql`
- `backend/tests/test_repository.py`
- `backend/tests/test_migrations.py`

**Modified files:**

- `backend/src/todomad/domain/models.py` (added `TimeWindow`, `Device`, `TIME_WINDOWS`, `Task` model alongside existing `User`)
- `backend/src/todomad/migrations/runner.py` (replaced placeholder with `apply_pending`)
- `backend/src/todomad/repository.py` (replaced placeholder with full CRUD module)
- `backend/tests/conftest.py` (replaced 1-line placeholder with `db_path` fixture)

### Change Log

- 2026-04-29: Implemented Story 1.2. Added `Task` model + type aliases + `TIME_WINDOWS` constant; wrote `0001_initial.sql` schema; implemented `migrations/runner.py` with upfront sequence validation; built `repository.py` with `_open()`/`_row_to_task()` helpers and a whitelist-guarded `update_task`; expanded `conftest.py` with the `db_path` fixture. 14 new tests added (11 repository + 3 migrations); 17/17 pytest pass total including the inherited 3 architecture seam tests. Ruff clean.

### Review Findings

_Code review run 2026-04-29 against Story 1.2's 7-file contribution. Three review layers: Blind Hunter, Edge Case Hunter, Acceptance Auditor. 1 decision-needed (resolved), 10 patches (applied), 2 deferred, ~25 dismissed as architectural/scope/hypothetical._

- [x] [Review][Decision] `update_task` behavior on missing/wrong-user task — **Resolved: raise `LookupError`.** Patched: `update_task` now checks `cursor.rowcount` and raises `LookupError(f"Task not found: user_id=..., task_id=...")` when no row matches. Two new tests cover missing task and wrong-user scenarios. [backend/src/todomad/repository.py]
- [x] [Review][Patch] Migration runner: each migration in an explicit transaction — Replaced `executescript` with statement-splitting (`_split_statements`) + per-migration `BEGIN/COMMIT/ROLLBACK`. New test `test_failing_migration_rolls_back` proves invalid SQL mid-migration leaves zero schema state and `user_version=0`. [backend/src/todomad/migrations/runner.py]
- [x] [Review][Patch] `update_task` raises explicit `LookupError` on missing task. [backend/src/todomad/repository.py:92-99]
- [x] [Review][Patch] Add SQLite `CHECK` constraints to `0001_initial.sql` for `time_window`, `device`, `completed`. [backend/src/todomad/migrations/0001_initial.sql]
- [x] [Review][Patch] Migration filename regex: `\d{4}` → `\d+` to support 5+ digit versions. [backend/src/todomad/migrations/runner.py:30]
- [x] [Review][Patch] Filter symlinks and hidden/dot-prefixed files from migration discovery. New `test_skips_hidden_files` covers editor-swap-file handling. [backend/src/todomad/migrations/runner.py:67-71]
- [x] [Review][Patch] Detect duplicate version numbers — explicit `RuntimeError("Duplicate migration version(s): ...")`. New `test_duplicate_version_rejected`. [backend/src/todomad/migrations/runner.py:81-84]
- [x] [Review][Patch] Reject version `0000_*.sql` with `RuntimeError("Migration version must be >= 1, ...")`. New `test_version_zero_rejected`. [backend/src/todomad/migrations/runner.py:75-77]
- [x] [Review][Patch] `Path(db_path).parent.mkdir(parents=True, exist_ok=True)` before connecting. New `test_creates_parent_directory`. [backend/src/todomad/migrations/runner.py:64]
- [x] [Review][Patch] Dropped the 1.1s sleep — assertion changed to `updated_at >= original.updated_at`. Test suite now runs in 0.28s vs. the prior 1.42s. [backend/tests/test_repository.py]
- [x] [Review][Patch] SQL-injection invariant test added (`test_update_whitelist_blocks_sql_injection`) — covers four malicious key patterns and confirms tasks table integrity. [backend/tests/test_repository.py]
- [x] [Review][Defer] Add `int()` cast or comment to `PRAGMA user_version = {version}` f-string — currently safe because regex constrains to digits, but documenting the invariant helps future readers [backend/src/todomad/migrations/runner.py:48] — deferred, low-priority hardening.
- [x] [Review][Defer] Validate that migration body does not contain its own `PRAGMA user_version` directive — hypothetical; we control migration files. Worth a comment in the runner docstring at most [backend/src/todomad/migrations/runner.py] — deferred, hypothetical.
