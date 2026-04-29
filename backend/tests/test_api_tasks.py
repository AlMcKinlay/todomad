"""Integration tests for the tasks API — `/api/tasks` CRUD + list endpoint.

Tests run end-to-end through FastAPI: real Pydantic validation, real
SQLite via the `db_path` fixture from conftest, real predicate + chips.
No mocks.

Notes on fixtures:
- `db_path` (from conftest) creates a tmp SQLite file, applies migrations,
  and monkey-patches TODOMAD_DB_PATH.
- `client` is the FastAPI TestClient. Bare construction (no `with`) skips
  lifespan startup — migrations are already applied by `db_path`.
- 2026-04-29 is a Wednesday and is the project-wide pivot date.

Chip text literals (`"phone only"`, `"morning only"`) appear here
intentionally to verify the BE-computed text reaches the wire. The
NFR-A5 grep test scans only `src/todomad/`, so test files are exempt.
"""

import re

import pytest
from fastapi.testclient import TestClient

from todomad.main import app

ACTIONABLE_NOW = "2026-04-29T14:00:00"  # afternoon, Wednesday

# AC8 wire format: ISO 8601 wall-clock string, no `Z`, no offset, separator
# may be `T` (Pydantic-emitted) or space (SQLite `datetime('now')`-emitted).
_WALL_CLOCK_RE = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(\.\d+)?")


def _assert_wall_clock(value: str) -> None:
    assert _WALL_CLOCK_RE.fullmatch(value), f"not a wall-clock timestamp: {value!r}"
    assert "Z" not in value, f"timestamp must not carry Z suffix (FR28): {value!r}"
    assert "+" not in value, f"timestamp must not carry tz offset (FR28): {value!r}"


@pytest.fixture
def client(db_path):
    """FastAPI TestClient against the tmp DB.

    Bare TestClient (no `with`) — skips lifespan, relies on the `db_path`
    fixture having already applied migrations.
    """
    return TestClient(app)


# ---------------------------------------------------------------------------
# POST /api/tasks
# ---------------------------------------------------------------------------


def test_post_creates_task(client):
    response = client.post(
        "/api/tasks",
        json={
            "title": "buy milk",
            "start_date": None,
            "time_window": "morning",
            "device": "any",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body["id"], int)
    assert body["user_id"] == 1
    assert body["title"] == "buy milk"
    assert body["start_date"] is None
    assert body["time_window"] == "morning"
    assert body["device"] == "any"
    assert body["completed"] is False
    _assert_wall_clock(body["created_at"])
    _assert_wall_clock(body["updated_at"])


def test_post_persists_task(client):
    posted = client.post("/api/tasks", json={"title": "persisted"}).json()
    response = client.get("/api/tasks", params={"now": ACTIONABLE_NOW, "device": "desktop"})
    assert response.status_code == 200
    listed_ids = {t["id"] for t in response.json()}
    assert posted["id"] in listed_ids


def test_post_default_device_is_any(client):
    response = client.post("/api/tasks", json={"title": "x"})
    assert response.status_code == 200
    assert response.json()["device"] == "any"


def test_post_rejects_malformed_start_date(client):
    for bad in ["", "not-a-date", "2026-13-01"]:
        response = client.post("/api/tasks", json={"title": "x", "start_date": bad})
        assert response.status_code == 422, f"Expected 422 for start_date={bad!r}"


def test_post_rejects_invalid_time_window(client):
    response = client.post("/api/tasks", json={"title": "x", "time_window": "evening_late"})
    assert response.status_code == 422


def test_post_rejects_invalid_task_device(client):
    response = client.post("/api/tasks", json={"title": "x", "device": "tablet"})
    assert response.status_code == 422


def test_post_rejects_extra_field(client):
    response = client.post("/api/tasks", json={"title": "x", "foo": "bar"})
    assert response.status_code == 422


def test_post_rejects_empty_title(client):
    response = client.post("/api/tasks", json={"title": ""})
    assert response.status_code == 422


def test_post_rejects_whitespace_title(client):
    response = client.post("/api/tasks", json={"title": "   \t\n  "})
    assert response.status_code == 422


def test_post_rejects_oversized_title(client):
    response = client.post("/api/tasks", json={"title": "x" * 501})
    assert response.status_code == 422


def test_post_strips_title_whitespace(client):
    response = client.post("/api/tasks", json={"title": "  buy milk  "})
    assert response.status_code == 200
    assert response.json()["title"] == "buy milk"


def test_post_rejects_zero_width_only_title(client):
    """Zero-width chars (U+200B/200C/200D/FEFF) survive str.strip() and would
    create a render-blank row if not explicitly rejected."""
    response = client.post("/api/tasks", json={"title": "​‌‍﻿"})
    assert response.status_code == 422


def test_post_rejects_control_char_only_title(client):
    response = client.post("/api/tasks", json={"title": "\x00\x01\x02"})
    assert response.status_code == 422


def test_post_accepts_unicode_title(client):
    """Sanity check: invisible-only rejection must not block legitimate
    non-ASCII titles."""
    response = client.post("/api/tasks", json={"title": "café résumé 日本"})
    assert response.status_code == 200
    assert response.json()["title"] == "café résumé 日本"


def test_post_rejects_compact_iso_date(client):
    """AC7 pins start_date to YYYY-MM-DD; Python's relaxed parser also accepts
    compact 20260429, ISO-week, and ordinal forms — explicitly reject them."""
    response = client.post("/api/tasks", json={"title": "x", "start_date": "20260429"})
    assert response.status_code == 422


def test_post_rejects_iso_week_date(client):
    response = client.post("/api/tasks", json={"title": "x", "start_date": "2026-W18-3"})
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# PATCH /api/tasks/{id}
# ---------------------------------------------------------------------------


def _create(client, **overrides):
    payload = {"title": "seed", **overrides}
    return client.post("/api/tasks", json=payload).json()


def test_patch_updates_single_field(client):
    task = _create(client, title="old", time_window="morning")
    response = client.patch(f"/api/tasks/{task['id']}", json={"title": "renamed"})
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "renamed"
    assert body["time_window"] == "morning"  # untouched
    assert body["device"] == "any"


def test_patch_atomic_multi_field(client):
    task = _create(client)
    response = client.patch(
        f"/api/tasks/{task['id']}",
        json={"title": "x", "time_window": "morning"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "x"
    assert body["time_window"] == "morning"


def test_patch_completed_toggles_both_directions(client):
    task = _create(client)
    on = client.patch(f"/api/tasks/{task['id']}", json={"completed": True})
    assert on.status_code == 200
    assert on.json()["completed"] is True

    off = client.patch(f"/api/tasks/{task['id']}", json={"completed": False})
    assert off.status_code == 200
    assert off.json()["completed"] is False


def test_patch_missing_task_returns_404(client):
    response = client.patch("/api/tasks/99999", json={"title": "x"})
    assert response.status_code == 404


def test_patch_empty_body_returns_422(client):
    task = _create(client)
    response = client.patch(f"/api/tasks/{task['id']}", json={})
    assert response.status_code == 422


def test_patch_unknown_field_returns_422(client):
    task = _create(client)
    response = client.patch(f"/api/tasks/{task['id']}", json={"foo": "bar"})
    assert response.status_code == 422


def test_patch_rejects_malformed_start_date(client):
    task = _create(client)
    response = client.patch(f"/api/tasks/{task['id']}", json={"start_date": "garbage"})
    assert response.status_code == 422


def test_patch_rejects_empty_title(client):
    task = _create(client)
    response = client.patch(f"/api/tasks/{task['id']}", json={"title": ""})
    assert response.status_code == 422


def test_patch_rejects_whitespace_title(client):
    task = _create(client)
    response = client.patch(f"/api/tasks/{task['id']}", json={"title": "   "})
    assert response.status_code == 422


def test_patch_strips_title_whitespace(client):
    task = _create(client)
    response = client.patch(f"/api/tasks/{task['id']}", json={"title": "  renamed  "})
    assert response.status_code == 200
    assert response.json()["title"] == "renamed"


def test_patch_rejects_zero_task_id(client):
    response = client.patch("/api/tasks/0", json={"title": "x"})
    assert response.status_code == 422


def test_patch_rejects_negative_task_id(client):
    response = client.patch("/api/tasks/-1", json={"title": "x"})
    assert response.status_code == 422


def test_patch_rejects_overflow_task_id(client):
    """task_id larger than SQLite's INT64 max must 422 at the API boundary,
    not 500 with an unhandled OverflowError."""
    response = client.patch(f"/api/tasks/{2**63}", json={"title": "x"})
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# DELETE /api/tasks/{id}
# ---------------------------------------------------------------------------


def test_delete_returns_204(client):
    task = _create(client)
    response = client.delete(f"/api/tasks/{task['id']}")
    assert response.status_code == 204
    assert response.content == b""


def test_delete_removes_from_list(client):
    task = _create(client, title="will-be-deleted")
    client.delete(f"/api/tasks/{task['id']}")
    listed = client.get("/api/tasks", params={"now": ACTIONABLE_NOW, "device": "desktop"}).json()
    assert all(t["id"] != task["id"] for t in listed)


def test_delete_missing_task_returns_204(client):
    response = client.delete("/api/tasks/99999")
    assert response.status_code == 204


def test_delete_rejects_zero_task_id(client):
    response = client.delete("/api/tasks/0")
    assert response.status_code == 422


def test_delete_rejects_negative_task_id(client):
    response = client.delete("/api/tasks/-1")
    assert response.status_code == 422


def test_delete_rejects_overflow_task_id(client):
    response = client.delete(f"/api/tasks/{2**63}")
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# GET /api/tasks — query validation
# ---------------------------------------------------------------------------


def test_get_requires_now_query_param(client):
    response = client.get("/api/tasks", params={"device": "desktop"})
    assert response.status_code == 422
    assert any("now" in err.get("loc", []) for err in response.json().get("detail", []))


def test_get_requires_device_query_param(client):
    response = client.get("/api/tasks", params={"now": ACTIONABLE_NOW})
    assert response.status_code == 422
    assert any("device" in err.get("loc", []) for err in response.json().get("detail", []))


def test_get_rejects_device_any(client):
    response = client.get("/api/tasks", params={"now": ACTIONABLE_NOW, "device": "any"})
    assert response.status_code == 422


def test_get_rejects_invalid_device(client):
    response = client.get("/api/tasks", params={"now": ACTIONABLE_NOW, "device": "tablet"})
    assert response.status_code == 422


def test_get_rejects_tz_aware_now_with_z_suffix(client):
    response = client.get(
        "/api/tasks",
        params={"now": "2026-04-29T14:00:00Z", "device": "desktop"},
    )
    assert response.status_code == 422


def test_get_rejects_tz_aware_now_with_offset(client):
    response = client.get(
        "/api/tasks",
        params={"now": "2026-04-29T14:00:00+01:00", "device": "desktop"},
    )
    assert response.status_code == 422


def test_get_rejects_bare_date_now(client):
    """`now` must be a full datetime; bare-date strings would silently
    evaluate predicates at midnight and produce wrong actionability verdicts."""
    response = client.get(
        "/api/tasks",
        params={"now": "2026-04-29", "device": "desktop"},
    )
    assert response.status_code == 422


def test_get_accepts_lowercase_t_now(client):
    """Python 3.11+ ISO 8601 parser accepts lowercase `t` as separator.
    The bare-date guard must not reject it as a false-positive."""
    client.post("/api/tasks", json={"title": "anytime"})
    response = client.get(
        "/api/tasks",
        params={"now": "2026-04-29t14:00:00", "device": "desktop"},
    )
    assert response.status_code == 200
    assert response.json()[0]["is_actionable"] is True


# ---------------------------------------------------------------------------
# GET /api/tasks — predicate annotation
# ---------------------------------------------------------------------------


def test_get_annotates_actionable_task(client):
    _create(client, title="anytime")
    listed = client.get("/api/tasks", params={"now": ACTIONABLE_NOW, "device": "desktop"}).json()
    assert len(listed) == 1
    assert listed[0]["is_actionable"] is True
    assert listed[0]["reason_chip"] is None


def test_get_annotates_device_suppressed_task(client):
    _create(client, title="phone-only", device="phone")
    listed = client.get("/api/tasks", params={"now": ACTIONABLE_NOW, "device": "desktop"}).json()
    assert listed[0]["is_actionable"] is False
    assert listed[0]["reason_chip"] == "phone only"


def test_get_annotates_window_suppressed_task(client):
    _create(client, title="morning-task", time_window="morning")
    listed = client.get(
        "/api/tasks",
        params={"now": ACTIONABLE_NOW, "device": "desktop"},  # afternoon
    ).json()
    assert listed[0]["is_actionable"] is False
    assert listed[0]["reason_chip"] == "morning only"


def test_get_returns_all_tasks_not_filtered(client):
    _create(client, title="actionable")
    _create(client, title="suppressed", device="phone")
    listed = client.get("/api/tasks", params={"now": ACTIONABLE_NOW, "device": "desktop"}).json()
    assert len(listed) == 2
    actionables = {t["title"]: t["is_actionable"] for t in listed}
    assert actionables == {"actionable": True, "suppressed": False}
