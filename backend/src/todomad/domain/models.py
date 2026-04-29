"""Pydantic v2 models for the API boundary.

All API-boundary models use strict mode (`ConfigDict(strict=True)`) to
prevent silent type coercion.

Type aliases `TimeWindow` and `Device` are `Literal` strings rather than
`Enum` so they line up directly with the snake_case JSON wire format —
zero conversion code needed at the FE/BE seam.

`RequestDevice` is intentionally narrower than `Device`: a *task* can target
"any" device, but a *request* always comes from a concrete device. Using the
shared `Device` for the GET query param caused predicate misbehaviour
(see deferred-work.md: "Request-side device='any' mishandled").
"""

import re
import unicodedata
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

TimeWindow = Literal["morning", "afternoon", "evening"]
Device = Literal["phone", "desktop", "any"]
RequestDevice = Literal["phone", "desktop"]

TIME_WINDOWS: dict[TimeWindow, tuple[int, int]] = {
    "morning": (6, 12),
    "afternoon": (12, 18),
    "evening": (18, 23),
}


_TITLE_MAX_LEN = 500
_DATE_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")
# Unicode categories that produce no visible glyph: control bytes, format /
# zero-width chars, combining marks, and the various separator categories.
# A title made up exclusively of these renders empty in any UI even though
# str.strip() leaves them in place.
_INVISIBLE_CATEGORIES = frozenset({"Cc", "Cf", "Mn", "Zs", "Zl", "Zp"})


def _validate_iso_date(value: str | None) -> str | None:
    """Reject anything that isn't `YYYY-MM-DD`.

    Closes a Story 1.3 deferred item: malformed `start_date` strings
    previously crashed the predicate via `date.fromisoformat`. AC7 pins
    the wire format to `YYYY-MM-DD` exactly — Python's relaxed parser
    also accepts compact (`20260429`), ISO-week (`2026-W18-3`), and
    ordinal (`2026-119`) forms, so we anchor the regex up front.
    """
    if value is None:
        return value
    if not _DATE_PATTERN.fullmatch(value):
        raise ValueError(f"start_date must be YYYY-MM-DD: got {value!r}")
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"start_date is not a valid date: {exc}") from exc
    return value


def _validate_title(value: str | None) -> str | None:
    """Strip surrounding whitespace; reject empty/invisible-only and oversized titles.

    Stored value is the stripped form so the DB doesn't accumulate
    leading/trailing whitespace variants of the same task. `str.strip()`
    only handles standard whitespace, so we additionally reject titles
    whose every char falls in an invisible Unicode category — otherwise
    e.g. `"​​​"` (three zero-width spaces) would pass
    the empty-check and create a render-blank row.
    """
    if value is None:
        return value
    stripped = value.strip()
    if not stripped or all(unicodedata.category(c) in _INVISIBLE_CATEGORIES for c in stripped):
        raise ValueError("title must not be empty or whitespace-only")
    if len(stripped) > _TITLE_MAX_LEN:
        raise ValueError(
            f"title must be {_TITLE_MAX_LEN} characters or fewer (got {len(stripped)})"
        )
    return stripped


class User(BaseModel):
    model_config = ConfigDict(strict=True)

    id: int
    name: str


class Task(BaseModel):
    model_config = ConfigDict(strict=True)

    id: int | None = None
    user_id: int
    title: str
    start_date: str | None = None
    time_window: TimeWindow | None = None
    device: Device = "any"
    completed: bool = False
    created_at: str
    updated_at: str


class TaskCreate(BaseModel):
    """Request body for `POST /api/tasks`."""

    model_config = ConfigDict(strict=True, extra="forbid")

    title: str
    start_date: str | None = None
    time_window: TimeWindow | None = None
    device: Device = "any"

    @field_validator("title", mode="after")
    @classmethod
    def _check_title(cls, value: str) -> str:
        result = _validate_title(value)
        assert result is not None  # title is required (str, not str | None) on TaskCreate
        return result

    @field_validator("start_date", mode="after")
    @classmethod
    def _check_start_date(cls, value: str | None) -> str | None:
        return _validate_iso_date(value)


class TaskUpdate(BaseModel):
    """Request body for `PATCH /api/tasks/{id}`. All fields optional."""

    model_config = ConfigDict(strict=True, extra="forbid")

    title: str | None = None
    start_date: str | None = None
    time_window: TimeWindow | None = None
    device: Device | None = None
    completed: bool | None = None

    @field_validator("title", mode="after")
    @classmethod
    def _check_title(cls, value: str | None) -> str | None:
        return _validate_title(value)

    @field_validator("start_date", mode="after")
    @classmethod
    def _check_start_date(cls, value: str | None) -> str | None:
        return _validate_iso_date(value)

    @model_validator(mode="after")
    def _at_least_one_field(self) -> "TaskUpdate":
        if all(getattr(self, name) is None for name in self.__class__.model_fields):
            raise ValueError("no fields to update")
        return self


class TaskResponse(Task):
    """List-endpoint response shape: a Task plus predicate annotations.

    `is_actionable` is the result of `predicate.is_actionable(task, now, device)`.
    `reason_chip` is the BE-computed chip text for the first-failing condition,
    or None when the task is actionable.
    """

    is_actionable: bool
    reason_chip: str | None
