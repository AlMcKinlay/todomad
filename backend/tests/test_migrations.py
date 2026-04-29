"""Migration runner contract tests."""

import sqlite3

import pytest

from todomad.migrations import runner


def _user_version(db_path: str) -> int:
    with sqlite3.connect(db_path) as conn:
        return conn.execute("PRAGMA user_version").fetchone()[0]


def test_apply_on_fresh_db_sets_user_version(tmp_path):
    db = tmp_path / "fresh.db"
    runner.apply_pending(str(db))

    assert _user_version(str(db)) == 1
    with sqlite3.connect(db) as conn:
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='tasks'")
        assert cursor.fetchone() is not None


def test_apply_twice_is_noop(tmp_path):
    db = tmp_path / "fresh.db"
    runner.apply_pending(str(db))
    first = _user_version(str(db))
    runner.apply_pending(str(db))
    second = _user_version(str(db))
    assert first == second == 1


def test_out_of_order_rejected(tmp_path):
    """A pending sequence with gaps must raise before applying anything."""
    db = tmp_path / "fresh.db"
    fake_migrations = tmp_path / "migrations"
    fake_migrations.mkdir()
    (fake_migrations / "0001_a.sql").write_text("CREATE TABLE a (id INTEGER);")
    (fake_migrations / "0003_c.sql").write_text("CREATE TABLE c (id INTEGER);")

    with pytest.raises(RuntimeError, match="Out-of-order"):
        runner.apply_pending(str(db), migrations_dir=fake_migrations)

    # Confirm zero partial state — neither table was applied.
    assert _user_version(str(db)) == 0
    with sqlite3.connect(db) as conn:
        rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        assert rows == []


def test_duplicate_version_rejected(tmp_path):
    db = tmp_path / "fresh.db"
    fake_migrations = tmp_path / "migrations"
    fake_migrations.mkdir()
    (fake_migrations / "0001_a.sql").write_text("CREATE TABLE a (id INTEGER);")
    (fake_migrations / "0001_b.sql").write_text("CREATE TABLE b (id INTEGER);")

    with pytest.raises(RuntimeError, match="Duplicate migration version"):
        runner.apply_pending(str(db), migrations_dir=fake_migrations)


def test_version_zero_rejected(tmp_path):
    db = tmp_path / "fresh.db"
    fake_migrations = tmp_path / "migrations"
    fake_migrations.mkdir()
    (fake_migrations / "0000_zero.sql").write_text("CREATE TABLE z (id INTEGER);")

    with pytest.raises(RuntimeError, match="version must be >= 1"):
        runner.apply_pending(str(db), migrations_dir=fake_migrations)


def test_creates_parent_directory(tmp_path):
    """First-run scenario: the data/ directory may not exist yet."""
    db = tmp_path / "nested" / "deeper" / "todomad.db"
    assert not db.parent.exists()

    runner.apply_pending(str(db))

    assert db.parent.is_dir()
    assert _user_version(str(db)) == 1


def test_failing_migration_rolls_back(tmp_path):
    """A migration that fails partway must leave user_version unchanged
    and roll back any DDL it had applied so far."""
    db = tmp_path / "fresh.db"
    fake_migrations = tmp_path / "migrations"
    fake_migrations.mkdir()
    # Migration 0001 has two statements. The second is invalid SQL.
    (fake_migrations / "0001_partial.sql").write_text(
        "CREATE TABLE good (id INTEGER);\nCREATE TABLE bad (this is not valid sql);"
    )

    with pytest.raises(sqlite3.OperationalError):
        runner.apply_pending(str(db), migrations_dir=fake_migrations)

    # user_version must not have been bumped, and the `good` table must
    # have been rolled back.
    assert _user_version(str(db)) == 0
    with sqlite3.connect(db) as conn:
        rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        assert rows == []


def test_skips_hidden_files(tmp_path):
    """Editor swap files (.0001_x.sql.swp etc.) should not be treated as
    migrations."""
    db = tmp_path / "fresh.db"
    fake_migrations = tmp_path / "migrations"
    fake_migrations.mkdir()
    (fake_migrations / "0001_real.sql").write_text("CREATE TABLE t (id INTEGER);")
    (fake_migrations / ".0001_swap.sql").write_text("CREATE TABLE swap (id INTEGER);")

    runner.apply_pending(str(db), migrations_dir=fake_migrations)

    assert _user_version(str(db)) == 1
    with sqlite3.connect(db) as conn:
        names = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        assert names == {"t"}
