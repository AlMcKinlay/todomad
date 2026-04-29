"""Repository contract tests — exercise the CRUD API against a real SQLite DB.

Each test uses the `db_path` fixture from conftest.py, which provisions a
fresh tmp SQLite file with migrations applied.
"""

import sqlite3

import pytest

from todomad import repository

USER = 1


def test_create_then_list_round_trip(db_path):
    task = repository.create_task(
        user_id=USER,
        title="buy milk",
        start_date=None,
        time_window="morning",
        device="any",
    )
    assert task.id is not None
    assert task.user_id == USER
    assert task.title == "buy milk"
    assert task.start_date is None
    assert task.time_window == "morning"
    assert task.device == "any"
    assert task.completed is False

    listed = repository.list_tasks(USER)
    assert len(listed) == 1
    assert listed[0].id == task.id


def test_create_assigns_timestamps(db_path):
    task = repository.create_task(
        user_id=USER,
        title="x",
        start_date=None,
        time_window=None,
        device="any",
    )
    assert task.created_at != ""
    assert task.updated_at != ""


def test_update_changes_field_and_bumps_updated_at(db_path):
    original = repository.create_task(
        user_id=USER,
        title="old",
        start_date=None,
        time_window=None,
        device="any",
    )
    updated = repository.update_task(USER, original.id, title="new")
    assert updated.title == "new"
    # SQLite's datetime('now') has 1-second resolution — create and update
    # may share the same second. The contract: updated_at is no earlier than
    # the original.
    assert updated.updated_at >= original.updated_at


def test_set_completed_flips_both_directions(db_path):
    task = repository.create_task(
        user_id=USER,
        title="x",
        start_date=None,
        time_window=None,
        device="any",
    )
    flipped_on = repository.set_completed(USER, task.id, True)
    assert flipped_on.completed is True

    flipped_off = repository.set_completed(USER, task.id, False)
    assert flipped_off.completed is False


def test_delete_removes_row(db_path):
    task = repository.create_task(
        user_id=USER,
        title="x",
        start_date=None,
        time_window=None,
        device="any",
    )
    repository.delete_task(USER, task.id)
    assert repository.list_tasks(USER) == []


def test_delete_nonexistent_is_noop(db_path):
    # Should not raise.
    repository.delete_task(USER, 99999)


def test_list_returns_id_ascending(db_path):
    a = repository.create_task(USER, "a", None, None, "any")
    b = repository.create_task(USER, "b", None, None, "any")
    c = repository.create_task(USER, "c", None, None, "any")
    listed = repository.list_tasks(USER)
    assert [t.id for t in listed] == [a.id, b.id, c.id]


def test_list_filters_by_user_id(db_path):
    repository.create_task(1, "user-1 task", None, None, "any")
    repository.create_task(2, "user-2 task", None, None, "any")

    user_1_tasks = repository.list_tasks(1)
    assert len(user_1_tasks) == 1
    assert user_1_tasks[0].title == "user-1 task"

    user_2_tasks = repository.list_tasks(2)
    assert len(user_2_tasks) == 1
    assert user_2_tasks[0].title == "user-2 task"


def test_update_rejects_unknown_field(db_path):
    task = repository.create_task(USER, "x", None, None, "any")
    with pytest.raises(ValueError, match="Cannot update fields"):
        repository.update_task(USER, task.id, foo="bar")


def test_update_rejects_no_fields(db_path):
    task = repository.create_task(USER, "x", None, None, "any")
    with pytest.raises(ValueError, match="no fields"):
        repository.update_task(USER, task.id)


def test_update_raises_lookup_error_on_missing_task(db_path):
    with pytest.raises(LookupError, match="Task not found"):
        repository.update_task(USER, 99999, title="new")


def test_update_raises_lookup_error_on_wrong_user(db_path):
    task = repository.create_task(1, "user-1 task", None, None, "any")
    # user_id 2 does not own this task
    with pytest.raises(LookupError, match="Task not found"):
        repository.update_task(2, task.id, title="hacked")
    # confirm the task is unmodified
    listed = repository.list_tasks(1)
    assert listed[0].title == "user-1 task"


def test_update_whitelist_blocks_sql_injection(db_path):
    """Defense-in-depth: malicious key names must be rejected before they
    reach the SQL builder. The whitelist is the only thing standing between
    `**fields` and an f-string interpolation into raw SQL."""
    task = repository.create_task(USER, "intact", None, None, "any")

    malicious_keys = [
        "title; DROP TABLE tasks --",
        "title) UNION SELECT * FROM tasks --",
        "completed = 1, title",
        "title' OR '1'='1",
    ]
    for key in malicious_keys:
        with pytest.raises(ValueError, match="Cannot update fields"):
            repository.update_task(USER, task.id, **{key: "x"})

    # tasks table still intact and the row is unchanged
    listed = repository.list_tasks(USER)
    assert len(listed) == 1
    assert listed[0].title == "intact"


def test_old_task_still_in_list(db_path):
    """FR9 verification: tasks with old created_at are not auto-pruned."""
    task = repository.create_task(USER, "ancient", None, None, "any")

    # Poke the DB directly to backdate created_at. Tests can use sqlite3
    # against the same path the env-var-seamed repository points at.
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "UPDATE tasks SET created_at = '2020-01-01 00:00:00' WHERE id = ?",
            (task.id,),
        )

    listed = repository.list_tasks(USER)
    assert len(listed) == 1
    assert listed[0].id == task.id
    assert listed[0].created_at == "2020-01-01 00:00:00"
