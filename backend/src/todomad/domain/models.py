"""Pydantic v2 models for the API boundary.

All API-boundary models use strict mode (`ConfigDict(strict=True)`) to
prevent silent type coercion.

Type aliases `TimeWindow` and `Device` are `Literal` strings rather than
`Enum` so they line up directly with the snake_case JSON wire format —
zero conversion code needed at the FE/BE seam.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict

TimeWindow = Literal["morning", "afternoon", "evening"]
Device = Literal["phone", "desktop", "any"]

TIME_WINDOWS: dict[TimeWindow, tuple[int, int]] = {
    "morning": (6, 12),
    "afternoon": (12, 18),
    "evening": (18, 23),
}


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
