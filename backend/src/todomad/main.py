"""FastAPI application entrypoint.

Routes (mounted in later stories): /api/tasks, /api/settings, /api/export.
StaticFiles for the built frontend mounts in Story 1.6.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from todomad.config import cors_origins

app = FastAPI(title="todomad")

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)
