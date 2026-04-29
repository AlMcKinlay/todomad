"""Task CRUD + list endpoint — `GET/POST /api/tasks`, `PATCH/DELETE /api/tasks/{id}`.

Route handlers are thin: they validate via Pydantic, call `repository.*`,
and decorate list-endpoint responses with predicate-driven annotations.

Architectural seams enforced here:
  - NFR-A1: no `import sqlite3`, no SQL strings — repository owns persistence.
  - NFR-A3: every handler reads `user_id` from `auth.current_user()`, never
    from request data.
  - NFR-A5: chip text is pulled from `chips.compute_chip` — never spelled
    out as a literal in this file.
"""

import re
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, Response, status

from todomad import auth, repository
from todomad.domain import chips, predicate
from todomad.domain.models import (
    RequestDevice,
    Task,
    TaskCreate,
    TaskResponse,
    TaskUpdate,
)

router = APIRouter(prefix="/tasks", tags=["tasks"])

# Match exactly the bare-date wire form that Pydantic would silently coerce
# to midnight. Anything else — uppercase or lowercase `T` separator, space
# separator, with or without seconds/microseconds — is left to Pydantic.
_BARE_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _naive_now(
    request: Request,
    now: Annotated[
        datetime,
        Query(description="ISO 8601 wall-clock datetime, no Z, no offset (FR28)."),
    ],
) -> datetime:
    """Reject tz-aware datetimes and bare-date strings at the API boundary.

    Pydantic's `datetime` parser silently accepts both tz-aware values
    (e.g. `2026-04-29T14:00:00Z`) and date-only strings (e.g. `2026-04-29`,
    which becomes midnight). FR28 requires a naive wall-clock datetime, so
    we reject both forms. The raw query string is inspected because that
    bare-date/datetime distinction is lost post-parse; we use a strict
    regex (rather than an inverse-`T` check) so valid alternatives — RFC
    3339 space separator, lowercase-`t` per relaxed ISO 8601 — pass through.
    """
    raw = request.query_params.get("now", "")
    if _BARE_DATE.fullmatch(raw):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                "now must include a time component "
                "(e.g. 2026-04-29T14:00:00); bare dates are rejected"
            ),
        )
    if now.tzinfo is not None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                "now must be a naive datetime without timezone (FR28 wall-clock browser-local time)"
            ),
        )
    return now


@router.get("", response_model=list[TaskResponse])
def list_tasks(
    now: Annotated[datetime, Depends(_naive_now)],
    device: RequestDevice,
) -> list[TaskResponse]:
    user = auth.current_user()
    tasks = repository.list_tasks(user.id)
    return [
        TaskResponse(
            **t.model_dump(),
            is_actionable=predicate.is_actionable(t, now, device),
            reason_chip=chips.compute_chip(t, now, device),
        )
        for t in tasks
    ]


@router.post("", response_model=Task)
def create_task(payload: TaskCreate) -> Task:
    user = auth.current_user()
    return repository.create_task(
        user_id=user.id,
        title=payload.title,
        start_date=payload.start_date,
        time_window=payload.time_window,
        device=payload.device,
    )


@router.patch("/{task_id}", response_model=Task)
def update_task(task_id: Annotated[int, Path(gt=0, le=2**63 - 1)], payload: TaskUpdate) -> Task:
    user = auth.current_user()
    fields = payload.model_dump(exclude_none=True)
    try:
        return repository.update_task(user.id, task_id, **fields)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: Annotated[int, Path(gt=0, le=2**63 - 1)]) -> Response:
    user = auth.current_user()
    repository.delete_task(user.id, task_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
