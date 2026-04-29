"""FastAPI application entrypoint.

Migrations are applied at server boot via the `lifespan` context manager
rather than at import time. This keeps `import todomad.main` a pure
structural operation — tests, type checkers, and OpenAPI dumps don't touch
disk.

The built frontend is served from a `StaticFiles` mount on `/`. The mount
is registered AFTER the API router so `/api/*` requests always take
precedence over the static catch-all. If the configured static directory
does not exist (dev mode running uvicorn from `backend/` with no FE build),
the mount is skipped — dev mode keeps working without a build.
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from todomad import config
from todomad.api.tasks import router as tasks_router
from todomad.migrations import runner

_log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    runner.apply_pending(config.db_path())
    yield


app = FastAPI(
    title="todomad",
    lifespan=lifespan,
    # Serve OpenAPI artifacts under /api/* so the static mount on / can claim
    # the rest of the URL space without colliding with the doc routes.
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)

app.include_router(tasks_router, prefix="/api")

# Static mount MUST come after the API router. FastAPI checks routes in
# registration order; a "/" mount registered earlier would shadow `/api/*`.
_static_path = Path(config.static_dir())
if _static_path.is_dir():
    app.mount("/", StaticFiles(directory=str(_static_path), html=True), name="static")
else:
    # Warn loudly so a misconfigured CWD or a missing FE build doesn't fail
    # silently as a 404 on `/`. Dev mode (running uvicorn from `backend/`)
    # legitimately hits this path; the warning then identifies the resolved
    # absolute path the operator can correct.
    _log.warning(
        "Static dir %s does not exist (resolved from %s); / will return 404. "
        "Set TODOMAD_STATIC_DIR or run from a working directory where %s exists.",
        _static_path,
        _static_path.resolve(),
        config.static_dir(),
    )
