"""Reason chip vocabulary tests — covers FR25 templates and FR26 precedence."""

from datetime import datetime

from todomad.domain.chips import CHIP_TEMPLATES, compute_chip
from todomad.domain.models import Task

# 2026-04-29 is a Wednesday → %a = "Wed". Pick a fixed pivot for stability.
NOW = datetime(2026, 4, 29, 14, 0, 0)


def _task(
    *,
    start_date: str | None = None,
    time_window=None,
    device="any",
) -> Task:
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
# CHIP_TEMPLATES — each template renders the documented FR25 format.
# ---------------------------------------------------------------------------


def test_template_start_date_renders_short_weekday() -> None:
    """`starts {weekday}` uses %a short form. 2026-05-04 is a Monday."""
    task = _task(start_date="2026-05-04")
    assert CHIP_TEMPLATES["start_date"](task) == "starts Mon"


def test_template_time_window_renders_window_only() -> None:
    task = _task(time_window="evening")
    assert CHIP_TEMPLATES["time_window"](task) == "evening only"


def test_template_device_renders_device_only() -> None:
    task = _task(device="phone")
    assert CHIP_TEMPLATES["device"](task) == "phone only"


# ---------------------------------------------------------------------------
# compute_chip precedence (FR26): device > time_window > start_date.
# ---------------------------------------------------------------------------


def test_precedence_device_over_time_window() -> None:
    """When both device and time_window fail, the device chip wins."""
    task = _task(time_window="morning", device="desktop")
    # 14:00 → morning fails. Request device "phone" → desktop fails.
    chip = compute_chip(task, NOW, "phone")
    assert chip == "desktop only"


def test_precedence_time_window_over_start_date() -> None:
    """When both time_window and start_date fail, the time_window chip wins."""
    task = _task(start_date="2026-05-01", time_window="morning")
    # 2026-04-29 14:00 → start_date fails (future), time_window fails (afternoon).
    chip = compute_chip(task, NOW, "desktop")
    assert chip == "morning only"


def test_precedence_device_over_start_date() -> None:
    """device wins over start_date too (transitivity sanity check)."""
    task = _task(start_date="2026-05-01", device="desktop")
    chip = compute_chip(task, NOW, "phone")
    assert chip == "desktop only"


# ---------------------------------------------------------------------------
# Single-failing conditions return their own chip.
# ---------------------------------------------------------------------------


def test_only_start_date_fails_returns_starts_weekday() -> None:
    """2026-05-04 is a Monday."""
    task = _task(start_date="2026-05-04")
    chip = compute_chip(task, NOW, "desktop")
    assert chip == "starts Mon"


# ---------------------------------------------------------------------------
# Actionable task → None.
# ---------------------------------------------------------------------------


def test_actionable_task_returns_none() -> None:
    """Task with no constraints, valid context → not suppressed → None."""
    task = _task()
    assert compute_chip(task, NOW, "desktop") is None


def test_fully_matched_task_returns_none() -> None:
    """All three conditions pass → None."""
    task = _task(start_date="2026-04-29", time_window="afternoon", device="desktop")
    assert compute_chip(task, NOW, "desktop") is None
