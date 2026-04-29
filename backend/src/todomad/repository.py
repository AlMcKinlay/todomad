"""Repository module — single home for all SQL (NFR-A1).

Every task data access (read or write) routes through this module. No other
file under `backend/src/todomad/` may import `sqlite3` or contain SQL keyword
strings (enforced by the NFR-A1 grep test in `tests/test_architecture.py`).

Functions accept `user_id` as an explicit parameter; they never call
`current_user()` themselves (NFR-A3 belongs to the caller — usually the API
route handler).

Connection lifecycle: a fresh `sqlite3.connect()` per call. Cheap at V1 scale,
trivially testable via the `TODOMAD_DB_PATH` env-var seam in `config.py`.

Booleans are stored as INTEGER 0/1 in the DB; the `_row_to_task` helper is
the single conversion point (Architecture: "conversion happens in
repository.py only").
"""

import sqlite3

from todomad.config import db_path
from todomad.domain.models import Device, Task, TimeWindow

_ALLOWED_UPDATE_FIELDS = frozenset({"title", "start_date", "time_window", "device", "completed"})

_SELECT_COLUMNS = (
    "id, user_id, title, start_date, time_window, device, completed, created_at, updated_at"
)
_SELECT_BY_ID = f"SELECT {_SELECT_COLUMNS} FROM tasks WHERE user_id = ? AND id = ?"


def _open() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    return conn


def _row_to_task(row: sqlite3.Row) -> Task:
    return Task(
        id=row["id"],
        user_id=row["user_id"],
        title=row["title"],
        start_date=row["start_date"],
        time_window=row["time_window"],
        device=row["device"],
        completed=bool(row["completed"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def list_tasks(user_id: int) -> list[Task]:
    with _open() as conn:
        rows = conn.execute(
            f"SELECT {_SELECT_COLUMNS} FROM tasks WHERE user_id = ? ORDER BY id",
            (user_id,),
        ).fetchall()
    return [_row_to_task(r) for r in rows]


def create_task(
    user_id: int,
    title: str,
    start_date: str | None,
    time_window: TimeWindow | None,
    device: Device,
) -> Task:
    with _open() as conn:
        cursor = conn.execute(
            "INSERT INTO tasks (user_id, title, start_date, time_window, device) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, title, start_date, time_window, device),
        )
        new_id = cursor.lastrowid
        row = conn.execute(_SELECT_BY_ID, (user_id, new_id)).fetchone()
    return _row_to_task(row)


def update_task(user_id: int, task_id: int, **fields: object) -> Task:
    invalid = set(fields) - _ALLOWED_UPDATE_FIELDS
    if invalid:
        raise ValueError(f"Cannot update fields: {sorted(invalid)}")
    if not fields:
        raise ValueError("update_task called with no fields")

    sorted_keys = sorted(fields)
    set_clauses = ", ".join(f"{col} = ?" for col in sorted_keys)
    set_clauses += ", updated_at = datetime('now')"
    values: list[object] = [fields[col] for col in sorted_keys]
    values.extend([user_id, task_id])

    with _open() as conn:
        cursor = conn.execute(
            f"UPDATE tasks SET {set_clauses} WHERE user_id = ? AND id = ?",
            values,
        )
        if cursor.rowcount == 0:
            raise LookupError(f"Task not found: user_id={user_id}, task_id={task_id}")
        row = conn.execute(_SELECT_BY_ID, (user_id, task_id)).fetchone()
    return _row_to_task(row)


def set_completed(user_id: int, task_id: int, completed: bool) -> Task:
    return update_task(user_id, task_id, completed=completed)


def delete_task(user_id: int, task_id: int) -> None:
    with _open() as conn:
        conn.execute(
            "DELETE FROM tasks WHERE user_id = ? AND id = ?",
            (user_id, task_id),
        )
