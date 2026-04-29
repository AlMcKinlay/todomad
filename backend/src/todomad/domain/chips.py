"""Reason chip vocabulary — single home for chip text (NFR-A5).

Chip text is computed BE-side and shipped in the API response; the FE renders
it verbatim. This is the language-boundary realization of NFR-A5: chip
strings exist as literals nowhere except inside `CHIP_TEMPLATES` here.

`compute_chip` returns the text for the *first-failing* condition using
precedence `device > time_window > start_date` (FR26). Returns `None` when
the task is actionable.

The condition-pass helpers are reused from `predicate.py` rather than
re-implemented — predicate and chips co-evolve, and one canonical
implementation per condition keeps NFR-A2 honest.
"""

from collections.abc import Callable
from datetime import date, datetime

from todomad.domain.models import Device, Task
from todomad.domain.predicate import _device_passes, _start_date_passes, _time_window_passes

# Locale-independent English short weekday names. `strftime("%a")` honours
# `LC_TIME`, so on a non-English server it would emit e.g. "mer." (fr_FR) and
# silently violate FR25's vocabulary and the NFR-A5 architecture seam test.
_WEEKDAY_ABBR = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def _start_date_chip(task: Task) -> str:
    # Caller has already verified _start_date_passes returned False, so
    # task.start_date is non-None.
    assert task.start_date is not None
    weekday = _WEEKDAY_ABBR[date.fromisoformat(task.start_date).weekday()]
    return f"starts {weekday}"


def _time_window_chip(task: Task) -> str:
    return f"{task.time_window} only"


def _device_chip(task: Task) -> str:
    return f"{task.device} only"


CHIP_TEMPLATES: dict[str, Callable[[Task], str]] = {
    "start_date": _start_date_chip,
    "time_window": _time_window_chip,
    "device": _device_chip,
}


def compute_chip(task: Task, now: datetime, device: Device) -> str | None:
    """Return the first-failing condition's chip text, or None if actionable.

    Precedence per FR26: device > time_window > start_date.
    """
    if not _device_passes(task.device, device):
        return CHIP_TEMPLATES["device"](task)
    if not _time_window_passes(task.time_window, now.hour):
        return CHIP_TEMPLATES["time_window"](task)
    if not _start_date_passes(task.start_date, now.date()):
        return CHIP_TEMPLATES["start_date"](task)
    return None
