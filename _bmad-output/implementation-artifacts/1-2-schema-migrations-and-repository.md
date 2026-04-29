# Story 1.2: Schema, Migrations & Repository

Status: ready-for-dev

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

- [ ] **Task 1: Add type aliases and `TIME_WINDOWS` to `domain/models.py`** (AC: 3)
  - [ ] Define `TimeWindow = Literal["morning", "afternoon", "evening"]`
  - [ ] Define `Device = Literal["phone", "desktop", "any"]`
  - [ ] Define `TIME_WINDOWS: dict[TimeWindow, tuple[int, int]] = {"morning": (6, 12), "afternoon": (12, 18), "evening": (18, 23)}`
  - [ ] Both type aliases and the constant exported from `models.py` (no separate enum module — Architecture says aliases live alongside models)

- [ ] **Task 2: Add `Task` Pydantic model to `domain/models.py`** (AC: 3)
  - [ ] Define `Task(BaseModel)` with `model_config = ConfigDict(strict=True)`
  - [ ] Fields exactly per AC 3 — use `TimeWindow | None` and `Device` (no inline `Literal[...]`)
  - [ ] `id` defaults to `None` (DB assigns), other defaults follow schema (`completed: bool = False`, `device: Device = "any"`)
  - [ ] Boolean coercion: `completed` is `bool` in the model; repository converts to/from `INTEGER` 0/1 at the DB boundary (NOT in the model — see Architecture line 363)
  - [ ] Add unit-style import-only test ensuring `Task` instantiates and round-trips through `model_dump()` / `model_validate()` (catches Pydantic config drift)

- [ ] **Task 3: Write `0001_initial.sql`** (AC: 1)
  - [ ] Create `backend/src/todomad/migrations/0001_initial.sql` with the exact schema in AC 1 — copy from Architecture lines 221–233 verbatim (`CREATE TABLE IF NOT EXISTS tasks (...);` then `CREATE INDEX IF NOT EXISTS idx_tasks_user ON tasks(user_id);`)
  - [ ] Use `IF NOT EXISTS` on both statements so re-running on a partially-applied DB is safe

- [ ] **Task 4: Implement `migrations/runner.py`** (AC: 2, 5)
  - [ ] Replace placeholder file. Function signature: `def apply_pending(db_path: str, migrations_dir: Path | None = None) -> None`
  - [ ] When `migrations_dir is None`, default to `Path(__file__).parent` so production callers don't need to know the path
  - [ ] Algorithm:
    1. Open `sqlite3.connect(db_path)` (use `with` for transaction)
    2. Read `current = conn.execute("PRAGMA user_version").fetchone()[0]`
    3. List `*.sql` files in `migrations_dir` matching `r"^(\d{4})_.+\.sql$"`, parse their version numbers, sort ascending
    4. For each file with `version > current`: assert `version == current + 1` (out-of-order → `RuntimeError`), execute the SQL via `conn.executescript(sql)`, then `conn.execute(f"PRAGMA user_version = {version}")`, advance `current`
    5. Files with `version <= current` are skipped (no-op idempotency)
  - [ ] **Note:** `executescript` runs SQL outside a transaction in older SQLite, but Python's `with conn:` context still commits/rolls back the surrounding work — fine for our `IF NOT EXISTS` migrations
  - [ ] **Important:** This file is the only place outside `repository.py` permitted to use `sqlite3` (the NFR-A1 grep test allows it via the `migrations/` path exemption)

- [ ] **Task 5: Implement `repository.py`** (AC: 4, 5, 8)
  - [ ] Replace placeholder. `import sqlite3` at the top — this file is the **only** place under `src/todomad/` that should ever import `sqlite3` (besides `migrations/`)
  - [ ] Helper `_open() -> sqlite3.Connection` that calls `sqlite3.connect(config.db_path())` and sets `conn.row_factory = sqlite3.Row` so columns are accessible by name
  - [ ] Implement all five functions per AC 4 signatures
  - [ ] Every write wraps the connection in `with` (NFR-R3 transactional writes)
  - [ ] Reads use `WHERE user_id = ?` parameterised — never f-string interpolation of values into SQL
  - [ ] `update_task` whitelist: `_ALLOWED_UPDATE_FIELDS = {"title", "start_date", "time_window", "device", "completed"}`. Reject anything else with `ValueError`. Build `SET col = ?, ...` from sorted whitelist matches; always append `updated_at = datetime('now')` so any update bumps the timestamp
  - [ ] `set_completed` is sugar over `update_task` (`completed=completed`) — keeps a single SQL path
  - [ ] `delete_task` returns `None` (idempotent — deleting a non-existent id is a no-op, returning None; matches REST convention even though we don't surface 404 yet — that's Story 1.4's concern)
  - [ ] `_row_to_task(row) -> Task`: handles the `INTEGER → bool` conversion for `completed` (NFR — Architecture line 363: "conversion happens in `repository.py` only")

- [ ] **Task 6: Update `tests/conftest.py` with DB fixtures** (AC: 10)
  - [ ] Replace placeholder. Add a `db_path` fixture (function-scoped) that:
    - Creates `tmp_path / "test.db"` via the built-in `tmp_path` fixture
    - Calls `monkeypatch.setenv("TODOMAD_DB_PATH", str(test_db))`
    - Calls `migrations.runner.apply_pending(str(test_db))`
    - Yields `str(test_db)`
  - [ ] Function-scoped is correct — every test gets a fresh DB. Shared state across tests is a bug, not an optimisation
  - [ ] Document why we monkey-patch the env var rather than passing `db_path` everywhere: `repository.py` reads `config.db_path()` lazily, which reads `os.getenv` each call — env-var override is the cleanest seam

- [ ] **Task 7: Write `tests/test_repository.py`** (AC: 6, 9)
  - [ ] Use the `db_path` fixture from conftest; each test runs against an isolated tmp DB
  - [ ] Tests:
    1. `test_create_then_list_round_trip` — create one task, `list_tasks` returns it with all fields populated and `id` assigned by DB
    2. `test_create_assigns_timestamps` — `created_at` and `updated_at` are non-empty ISO strings after creation
    3. `test_update_changes_field_and_bumps_updated_at` — store `updated_at`, sleep ≥1s, `update_task(title="new")`, assert title changed and `updated_at` strictly greater than original
    4. `test_set_completed_flips_both_directions` — flip True, assert `completed=True`; flip False, assert `completed=False`
    5. `test_delete_removes_row` — create, delete, `list_tasks` returns empty
    6. `test_delete_nonexistent_is_noop` — `delete_task(user_id=1, task_id=99999)` does not raise
    7. `test_list_returns_id_ascending` — create three tasks, assert ids strictly ascending in `list_tasks` output
    8. `test_list_filters_by_user_id` — create one task as `user_id=1` and one as `user_id=2`; `list_tasks(user_id=1)` returns only the first
    9. `test_update_rejects_unknown_field` — `update_task(user_id=1, task_id=1, foo="bar")` raises `ValueError`
    10. **FR9 verification** — `test_old_task_still_in_list`: create a task, manually `UPDATE tasks SET created_at = '2020-01-01 00:00:00' WHERE id = ?` via direct `sqlite3.connect` in the test (acceptable — tests can poke the DB directly), then `list_tasks` returns the task unchanged
  - [ ] No mocks. SQLite is fast enough that real DB tests are simpler and more reliable

- [ ] **Task 8: Write `tests/test_migrations.py`** (AC: 7)
  - [ ] Tests:
    1. `test_apply_on_fresh_db_sets_user_version` — fresh tmp DB; `apply_pending`; assert `PRAGMA user_version` == 1 and `tasks` table exists
    2. `test_apply_twice_is_noop` — `apply_pending` twice; assert `user_version` still 1 (and assert no error raised)
    3. `test_out_of_order_rejected` — create tmp migrations dir with `0001_a.sql` and `0003_b.sql` (no `0002`), call `apply_pending(db, migrations_dir=tmp)`, assert `RuntimeError` raised after `0001` applied
  - [ ] Tests instantiate `apply_pending(db_path, migrations_dir=...)` directly — they do NOT depend on the production migrations folder (so adding `0002` later doesn't break test 1)

- [ ] **Task 9: Verify NFR-A1 still passes** (AC: 5)
  - [ ] Run `cd backend && uv run pytest tests/test_architecture.py` — all three tests still green
  - [ ] If NFR-A1 fails because of new SQL keywords in the codebase, the issue is in *test code* not production code. Test files live under `backend/tests/`, which is excluded from `PACKAGE_ROOT` by construction. If you're forced to edit the seam test, **stop and re-read** — production code should not be the source of the failure

- [ ] **Task 10: Final verification** (AC: all)
  - [ ] `cd backend && uv run ruff check .` → exit 0
  - [ ] `cd backend && uv run ruff format --check .` → exit 0
  - [ ] `cd backend && uv run pytest` → all tests pass (architecture seam tests + repository + migrations)
  - [ ] Manually inspect `repository.py` and confirm: every state-changing operation uses `with conn:`; every query is parameterised; the `_ALLOWED_UPDATE_FIELDS` whitelist guards `update_task`; `_row_to_task` does the INTEGER→bool conversion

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

_to be filled in by dev agent_

### Debug Log References

### Completion Notes List

### File List

### Change Log
