"""SQLite migration runner — applies numbered .sql files via PRAGMA user_version.

Schema version is tracked via SQLite's built-in `PRAGMA user_version`. Migration
files live next to this module as `<N..>_<short_name>.sql`. The runner:

1. Lists `.sql` files matching the numeric prefix pattern, sorted by version.
2. Reads the DB's current `user_version`.
3. Validates the pending sequence is contiguous (no gaps) BEFORE applying any.
4. Applies each pending migration inside an explicit transaction, then bumps
   `user_version`. A failure mid-migration rolls back the entire migration so
   `user_version` and schema state remain consistent.

Idempotent — re-running on an up-to-date DB is a no-op.

Note on SQL parsing: `_split_statements` is a naive splitter that handles
`-- line comments` and statement-terminating semicolons. It is NOT a full SQL
parser — semicolons inside string literals would misbehave. Migration files
should keep one statement per `;`-terminated chunk and avoid embedded
semicolons in literals.
"""

import re
import sqlite3
from collections import Counter
from pathlib import Path

_FILENAME = re.compile(r"^(\d+)_.+\.sql$")


def _split_statements(sql: str) -> list[str]:
    """Split a SQL script into individual statements, stripping line comments.

    Naive: doesn't handle semicolons inside string literals or block comments.
    Adequate for our controlled migration files.
    """
    out: list[str] = []
    buf: list[str] = []
    for line in sql.splitlines():
        without_comment = line.split("--", 1)[0]
        buf.append(without_comment)
        if without_comment.rstrip().endswith(";"):
            stmt = "\n".join(buf).strip().rstrip(";").strip()
            if stmt:
                out.append(stmt)
            buf = []
    if buf:
        stmt = "\n".join(buf).strip()
        if stmt:
            out.append(stmt)
    return out


def apply_pending(db_path: str, migrations_dir: Path | None = None) -> None:
    """Apply unapplied migrations in version order, each inside its own transaction.

    Raises RuntimeError if the pending sequence has gaps relative to the DB's
    current `user_version`, has duplicate version numbers, or includes a
    version-0 migration.
    """
    if migrations_dir is None:
        migrations_dir = Path(__file__).parent

    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    files: list[tuple[int, Path]] = []
    for f in migrations_dir.iterdir():
        if f.is_symlink() or not f.is_file():
            continue
        if f.name.startswith(".") or f.suffix != ".sql":
            continue
        m = _FILENAME.match(f.name)
        if not m:
            continue
        version = int(m.group(1))
        if version < 1:
            raise RuntimeError(f"Migration version must be >= 1, got {f.name}")
        files.append((version, f))

    versions = [v for v, _ in files]
    if len(versions) != len(set(versions)):
        counts = Counter(versions)
        duplicates = sorted(v for v, c in counts.items() if c > 1)
        raise RuntimeError(f"Duplicate migration version(s): {duplicates}")

    files.sort(key=lambda x: x[0])

    conn = sqlite3.connect(db_path, isolation_level=None)
    try:
        current = conn.execute("PRAGMA user_version").fetchone()[0]
        pending = [(v, p) for v, p in files if v > current]

        for i, (version, path) in enumerate(pending):
            expected = current + i + 1
            if version != expected:
                raise RuntimeError(
                    f"Out-of-order migration: expected {expected:04d}_*.sql, "
                    f"found {path.name} (current user_version={current})"
                )

        for version, path in pending:
            statements = _split_statements(path.read_text(encoding="utf-8"))
            conn.execute("BEGIN")
            try:
                for stmt in statements:
                    conn.execute(stmt)
                conn.execute(f"PRAGMA user_version = {int(version)}")
                conn.execute("COMMIT")
            except Exception:
                conn.execute("ROLLBACK")
                raise
    finally:
        conn.close()
