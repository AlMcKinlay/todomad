"""Pytest fixtures for the todomad backend.

`db_path` provides a per-test SQLite file with migrations applied. We monkey-
patch `TODOMAD_DB_PATH` rather than passing a path argument because
`repository.py` reads `config.db_path()` lazily on every call — the env var
is the cleanest dependency-injection seam for tests.
"""

import pytest

from todomad.migrations import runner


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    """Tmp SQLite DB with migrations applied. Function-scoped: every test
    gets a fresh DB."""
    test_db = tmp_path / "test.db"
    monkeypatch.setenv("TODOMAD_DB_PATH", str(test_db))
    runner.apply_pending(str(test_db))
    yield str(test_db)
