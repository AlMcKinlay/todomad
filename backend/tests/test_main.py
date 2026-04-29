"""Regression tests for `main.py` wiring — load-bearing route registration order.

The static mount on `/` is registered AFTER the API router (`/api`) because
FastAPI checks routes in registration order; a "/" mount registered earlier
would shadow `/api/*` requests and return `index.html` for them. There is no
linter that catches this — the smoke test only catches it if someone runs
`docker compose up`. This test pins the order programmatically.
"""

from starlette.routing import Mount

from todomad.main import app


def test_api_routes_are_registered_before_static_mount() -> None:
    """No `Mount("/")` may come before any `/api/*` route in the route list."""
    static_index: int | None = None
    api_indexes: list[int] = []

    for i, route in enumerate(app.routes):
        path = getattr(route, "path", "")
        if isinstance(route, Mount) and path == "":
            # Starlette stores the static mount with `path == ""` and
            # `path_format == "/"`. Catch via instance type.
            static_index = i
        elif path.startswith("/api"):
            api_indexes.append(i)

    if static_index is None:
        # Mount may be skipped if `frontend/dist` doesn't exist on the test
        # machine. That's fine — the order rule only matters when both
        # exist. We still want to assert the API routes themselves are
        # present.
        assert api_indexes, "expected /api/* routes to be registered"
        return

    assert api_indexes, "expected /api/* routes to be registered"
    earliest_api = min(api_indexes)
    assert earliest_api < static_index, (
        f"static mount (index {static_index}) registered before /api/* routes "
        f"(earliest at {earliest_api}); this would shadow the API. "
        "Reorder so include_router runs before app.mount in main.py."
    )
