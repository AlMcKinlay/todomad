"""Architecture seam tests — load-bearing CI gate for NFR-A1, NFR-A2, NFR-A5.

These grep-style tests assert structural properties that the codebase MUST
maintain across every story. Each one has a single named "home" file/dir;
violations elsewhere fail the build.

- NFR-A1: SQL only inside `repository.py` (and `migrations/` SQL files)
- NFR-A2: actionability / visibility logic only inside `domain/predicate.py`
- NFR-A5: reason-chip text strings only inside `domain/chips.py`
"""

import re
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent.parent / "src" / "todomad"
assert PACKAGE_ROOT.is_dir(), f"PACKAGE_ROOT not found: {PACKAGE_ROOT}"


def _python_files_under(root: Path) -> list[Path]:
    return [p for p in root.rglob("*.py") if "__pycache__" not in p.parts and not p.is_symlink()]


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# NFR-A1: SQL only inside repository.py
# ---------------------------------------------------------------------------

_SQL_KEYWORDS = re.compile(
    r"\b(SELECT|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM|CREATE\s+TABLE)\b",
    re.IGNORECASE,
)
_IMPORT_SQLITE = re.compile(r"^\s*import\s+sqlite3\b|^\s*from\s+sqlite3\b", re.MULTILINE)


def test_nfr_a1_no_sql_outside_repository() -> None:
    allowed_file = PACKAGE_ROOT / "repository.py"
    allowed_dir = PACKAGE_ROOT / "migrations"

    offenders: list[str] = []
    for py in _python_files_under(PACKAGE_ROOT):
        if py == allowed_file or py.is_relative_to(allowed_dir):
            continue
        text = _read(py)
        if _SQL_KEYWORDS.search(text) or _IMPORT_SQLITE.search(text):
            offenders.append(str(py.relative_to(PACKAGE_ROOT)))

    assert offenders == [], (
        f"NFR-A1 violation — SQL or `import sqlite3` outside repository.py: {offenders}"
    )


# ---------------------------------------------------------------------------
# NFR-A2: actionability/visibility logic only inside domain/predicate.py
# ---------------------------------------------------------------------------

_ACTIONABILITY_DEFS = re.compile(
    r"^\s*def\s+(is_actionable|should_show|is_visible)\b",
    re.MULTILINE,
)


def test_nfr_a2_no_actionability_logic_outside_predicate() -> None:
    allowed_file = PACKAGE_ROOT / "domain" / "predicate.py"

    offenders: list[str] = []
    for py in _python_files_under(PACKAGE_ROOT):
        if py == allowed_file:
            continue
        text = _read(py)
        if _ACTIONABILITY_DEFS.search(text):
            offenders.append(str(py.relative_to(PACKAGE_ROOT)))

    assert offenders == [], (
        f"NFR-A2 violation — actionability/visibility function defined outside "
        f"domain/predicate.py: {offenders}"
    )


# ---------------------------------------------------------------------------
# NFR-A5: reason-chip text strings only inside domain/chips.py
# ---------------------------------------------------------------------------
#
# Forbidden patterns target the V1 chip vocabulary defined in PRD FR25:
#   - `{window} only`  → morning/afternoon/evening only
#   - `{device} only`  → phone/desktop only
#   - `starts {weekday}` → starts Mon/Tue/Wed/Thu/Fri/Sat/Sun
#
# Only string literals are matched (must appear inside double or single quotes).
# This avoids false positives in docstrings that *describe* the vocabulary
# without containing the actual chip text.

_FORBIDDEN_CHIPS = [
    re.compile(r'["\'](morning|afternoon|evening)\s+only["\']'),
    re.compile(r'["\'](phone|desktop)\s+only["\']'),
    re.compile(r'["\']starts\s+(Mon|Tue|Wed|Thu|Fri|Sat|Sun)["\']'),
]


def test_nfr_a5_no_chip_text_outside_chips() -> None:
    allowed_file = PACKAGE_ROOT / "domain" / "chips.py"

    offenders: list[tuple[str, str]] = []
    for py in _python_files_under(PACKAGE_ROOT):
        if py == allowed_file:
            continue
        text = _read(py)
        for pattern in _FORBIDDEN_CHIPS:
            match = pattern.search(text)
            if match:
                offenders.append((str(py.relative_to(PACKAGE_ROOT)), match.group(0)))

    assert offenders == [], (
        f"NFR-A5 violation — chip text literal outside domain/chips.py: {offenders}"
    )
