"""Actionability predicate — single home for visibility logic (NFR-A2).

`is_actionable(task, now, device) -> bool` is the canonical FR11 predicate:
the logical AND across the three context conditions (start_date, time_window,
device). New suppression conditions extend this function (Journey 4).

`now` and `device` come from the caller (FR14). `now` is treated as wall-clock
browser-local time per FR28 — no timezone conversion, no server-side clock.

Note: `task.completed` is intentionally NOT a fourth condition here. FR11
defines the predicate as the AND of the three context fields; completed-task
filtering belongs at the view/API layer (Story 1.5 owns it).
"""

from datetime import date, datetime

from todomad.domain.models import TIME_WINDOWS, Device, Task, TimeWindow


def is_actionable(task: Task, now: datetime, device: Device) -> bool:
    """Return True iff all three context conditions pass (FR11)."""
    return (
        _start_date_passes(task.start_date, now.date())
        and _time_window_passes(task.time_window, now.hour)
        and _device_passes(task.device, device)
    )


def _start_date_passes(task_start_date: str | None, now_date: date) -> bool:
    if task_start_date is None:
        return True
    return date.fromisoformat(task_start_date) <= now_date


def _time_window_passes(task_window: TimeWindow | None, now_hour: int) -> bool:
    if task_window is None:
        return True
    start_h, end_h = TIME_WINDOWS[task_window]
    # FR13: inclusive start, exclusive end. At 12:00:00 sharp, morning fails.
    return start_h <= now_hour < end_h


def _device_passes(task_device: Device, request_device: Device) -> bool:
    return task_device == "any" or task_device == request_device
