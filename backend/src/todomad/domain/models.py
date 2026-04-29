"""Pydantic v2 models for the API boundary.

All API-boundary models use strict mode (`ConfigDict(strict=True)`) to
prevent silent type coercion. Story 1.2 adds `Task` and related types.
"""

from pydantic import BaseModel, ConfigDict


class User(BaseModel):
    model_config = ConfigDict(strict=True)

    id: int
    name: str
