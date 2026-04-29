"""Predicate acceptance tests — the load-bearing 7 brief scenarios.

These tests are the non-negotiable acceptance gate from the PRD risk strategy:
"If the tests pass, the predicate is shipped; if any test fails, no shipping
until fixed."

The 7 scenarios come verbatim from the product brief distillate (lines 84–92).
They test the FR11 logical-AND of three context conditions: start_date,
time_window, device. Plus an FR13 boundary test (12:00:00 excludes morning),
an FR12 sanity test (no constraints = always actionable), and an FR14
source-grep guard ensuring the predicate doesn't reach for a server clock or
device-detection module.
"""

import re
from datetime import date, datetime
from pathlib import Path

from todomad.domain.models import Task
from todomad.domain.predicate import is_actionable

# Fixed pivot date so "today" / "tomorrow" stay deterministic across runs.
PIVOT = date(2026, 4, 29)
TODAY_AT_09 = datetime(2026, 4, 29, 9, 0, 0)
TODAY_AT_14 = datetime(2026, 4, 29, 14, 0, 0)


def _task(
    *,
    start_date: str | None = None,
    time_window=None,
    device="any",
) -> Task:
    """Build a minimal Task for predicate testing. user_id/timestamps are
    irrelevant to is_actionable but Task is strict-mode Pydantic, so we
    must supply them."""
    return Task(
        id=1,
        user_id=1,
        title="t",
        start_date=start_date,
        time_window=time_window,
        device=device,
        completed=False,
        created_at="2026-04-29T00:00:00",
        updated_at="2026-04-29T00:00:00",
    )


# ---------------------------------------------------------------------------
# The 7 brief acceptance scenarios — verbatim from the brief distillate.
# ---------------------------------------------------------------------------


def test_scenario_1_start_tomorrow_hidden_today() -> None:
    """start = tomorrow, no other constraints, viewed today → hidden (start)."""
    task = _task(start_date="2026-04-30")  # PIVOT + 1
    assert is_actionable(task, TODAY_AT_14, "desktop") is False


def test_scenario_2_morning_window_at_14_hidden() -> None:
    """no start, window = morning, viewed at 14:00 → hidden (window)."""
    task = _task(time_window="morning")
    assert is_actionable(task, TODAY_AT_14, "desktop") is False


def test_scenario_3_morning_window_at_09_visible() -> None:
    """no start, window = morning, viewed at 09:00 → visible."""
    task = _task(time_window="morning")
    assert is_actionable(task, TODAY_AT_09, "desktop") is True


def test_scenario_4_desktop_only_on_phone_hidden() -> None:
    """device = desktop, viewed in mobile browser → hidden (device)."""
    task = _task(device="desktop")
    assert is_actionable(task, TODAY_AT_14, "phone") is False


def test_scenario_5_no_constraints_visible() -> None:
    """no constraints set → visible. (FR12)"""
    task = _task()
    assert is_actionable(task, TODAY_AT_14, "desktop") is True


def test_scenario_6_full_match_visible() -> None:
    """start = today, window = afternoon, device = desktop, at 14:00 desktop → visible."""
    task = _task(start_date="2026-04-29", time_window="afternoon", device="desktop")
    assert is_actionable(task, TODAY_AT_14, "desktop") is True


def test_scenario_7_full_match_wrong_device_hidden() -> None:
    """start = today, window = afternoon, device = desktop, at 14:00 phone → hidden (device)."""
    task = _task(start_date="2026-04-29", time_window="afternoon", device="desktop")
    assert is_actionable(task, TODAY_AT_14, "phone") is False


# ---------------------------------------------------------------------------
# FR13: inclusive-start, exclusive-end interval semantics.
# At 12:00:00 sharp, a `morning` task is no longer actionable.
# ---------------------------------------------------------------------------


def test_fr13_boundary_noon_excludes_morning() -> None:
    """At exactly 12:00:00, time_window=morning fails (exclusive end)."""
    task = _task(time_window="morning")
    noon = datetime(2026, 4, 29, 12, 0, 0)
    assert is_actionable(task, noon, "desktop") is False


def test_fr13_boundary_just_before_noon_includes_morning() -> None:
    """At 11:59:59, time_window=morning still passes."""
    task = _task(time_window="morning")
    just_before = datetime(2026, 4, 29, 11, 59, 59)
    assert is_actionable(task, just_before, "desktop") is True


def test_fr13_boundary_06_00_includes_morning() -> None:
    """At exactly 06:00:00, time_window=morning passes (inclusive start)."""
    task = _task(time_window="morning")
    six_am = datetime(2026, 4, 29, 6, 0, 0)
    assert is_actionable(task, six_am, "desktop") is True


# ---------------------------------------------------------------------------
# FR14: predicate evaluates against caller-supplied `now` and `device` only.
# Source-grep guard: predicate.py must not reach for a server clock or
# device-detection module.
# ---------------------------------------------------------------------------


def test_fr14_predicate_source_does_not_call_server_clock() -> None:
    """`predicate.py` must not import/use a server-side clock or device sniffer."""
    src = Path(__file__).resolve().parent.parent / "src" / "todomad" / "domain" / "predicate.py"
    text = src.read_text(encoding="utf-8")

    # Forbidden runtime calls that would bypass the caller-supplied values.
    forbidden_calls = [
        r"\bdatetime\.now\s*\(",
        r"\bdatetime\.utcnow\s*\(",
        r"\btime\.time\s*\(",
        r"\btime\.localtime\s*\(",
    ]
    for pattern in forbidden_calls:
        assert re.search(pattern, text) is None, (
            f"FR14 violation — predicate.py contains forbidden runtime call: {pattern}"
        )

    # Forbidden imports for device detection / timezone arithmetic.
    forbidden_imports = [
        r"^\s*import\s+platform\b",
        r"^\s*import\s+pytz\b",
        r"^\s*from\s+pytz\b",
        r"^\s*from\s+zoneinfo\b",
        r"^\s*from\s+user_agents\b",
    ]
    for pattern in forbidden_imports:
        assert re.search(pattern, text, re.MULTILINE) is None, (
            f"FR14 violation — predicate.py contains forbidden import: {pattern}"
        )
