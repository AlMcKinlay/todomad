"""Environment-driven configuration for todomad.

Reads three env vars with documented defaults; loads `backend/.env` in dev.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

_BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(_BACKEND_ROOT / ".env")


def db_path() -> str:
    return os.getenv("TODOMAD_DB_PATH", "./data/todomad.db")


def settings_path() -> str:
    return os.getenv("TODOMAD_SETTINGS_PATH", "./data/settings.json")


def cors_origins() -> list[str]:
    raw = os.getenv("TODOMAD_CORS_ORIGINS", "http://localhost:5173")
    return [o.strip() for o in raw.split(",") if o.strip()]


def static_dir() -> str:
    """Path to the built frontend (`frontend/dist`) for the StaticFiles mount.

    Default is CWD-relative: in the container `WORKDIR /app` makes this
    `/app/frontend/dist`; running uvicorn locally from `backend/` resolves to
    `backend/frontend/dist` which doesn't exist, so `main.py` skips the mount
    and dev mode keeps working. Operators can set an absolute path via env.
    """
    return os.getenv("TODOMAD_STATIC_DIR", "frontend/dist")
