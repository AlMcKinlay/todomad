"""FastAPI application entrypoint.

Migrations are applied at server boot via the `lifespan` context manager
rather than at import time. This keeps `import todomad.main` a pure
structural operation — tests, type checkers, and OpenAPI dumps don't touch
disk. Story 1.6 will add a `StaticFiles` mount for the built frontend.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from todomad import config
from todomad.api.tasks import router as tasks_router
from todomad.migrations import runner


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    runner.apply_pending(config.db_path())
    yield


app = FastAPI(title="todomad", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)

app.include_router(tasks_router, prefix="/api")
