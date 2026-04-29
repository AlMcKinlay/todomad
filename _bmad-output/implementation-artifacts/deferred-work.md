# Deferred Work

## Deferred from: code review of story-1-3 (2026-04-29)

- **Malformed/empty `start_date` string crashes the predicate path** — `date.fromisoformat("")` raises `ValueError`. Pydantic strict mode validates type (`str | None`), not ISO-date format; DB column has no CHECK constraint. A bad row blows up the entire list-tasks endpoint instead of suppressing one task. Story 1.4 owns API-boundary input validation. (`predicate.py:32`)
- **Evening time-window cliff at 23:00–23:59** — `TIME_WINDOWS["evening"] = (18, 23)` (`models.py:21`, Story 1.2) plus `start_h <= now_hour < end_h` semantics means 23:00–23:59 evening tasks render with `"evening only"` chip even though 23:30 is colloquially evening. Pre-existing PRD/Story 1.2 concern — confirm whether evening should be `(18, 24)`.
- **Request-side `device="any"` mishandled** — `Device = Literal["phone","desktop","any"]` is shared between task and request side. `_device_passes("desktop", "any")` returns False, so a request claiming device-agnostic against a desktop-only task is hidden with `"desktop only"` chip. Story 1.4 should narrow request-device to `Literal["phone","desktop"]` at the API boundary, or `_device_passes` should short-circuit True when `request_device == "any"`.
- **`now: datetime` accepts tz-aware values silently** — predicate uses `now.date()` and `now.hour` from whatever tz the caller passes. FR28 places burden on caller; a stray `datetime.utcnow()` from any future story produces wrong day/window verdicts at boundaries. Story 1.4 / FE seam should enforce naive datetime (e.g. `assert now.tzinfo is None` at the API entry).
- **FR14 source-grep regex evadable** — `test_predicate.py` checks for literal `datetime.now(`, `time.time(`, etc. Aliased imports (`import datetime as dt; dt.now()`) bypass it. Architecture seam test catches actual function-leakage (NFR-A2); tightening this regex is low value but not zero.

## Deferred from: code review of story-1-2 (2026-04-29)

- **`PRAGMA user_version` int cast / docstring** — current f-string is safe due to `\d{4}` regex, but a defensive `int()` cast or comment documenting the invariant would help future readers when the regex inevitably broadens.
- **Migration body PRAGMA user_version validation** — hypothetical: a migration file containing its own `PRAGMA user_version = N` would corrupt the runner's bookkeeping. We control all migration files, so this is a foot-gun for future maintainers, not a current bug.

## Deferred from: code review of story-1-1 (2026-04-29)

- **Vite scaffolding cleanup** — App.tsx demo JSX, App.css demo styles, index.css demo, frontend/README.md verbatim Vite template. Story 1.5 owns the real `<App>` and view shells.
- **External anchors missing `rel="noopener noreferrer"`** — 6 occurrences in `frontend/src/App.tsx`. Anchors will be removed when Story 1.5 replaces demo content.
- **Architecture seam test hardening** — NFR-A1 regex evades f-strings/comments/`cursor.execute`/non-`sqlite3` drivers; NFR-A2 misses `async def`, classes, lambdas, naming synonyms; NFR-A5 misses case variants and f-strings; `.pyi` files not scanned. Harden incrementally as Stories 1.2–1.6 add real code; vacuous-pass authorized by Dev Notes for now.
- **`load_dotenv()` and `cors_origins()` evaluated at module import** — breaks test isolation. Move to lazy / app-factory pattern when Story 1.4 lands integration tests that need env override.
- **No `Dockerfile` or `docker-compose.yml`** — `.dockerignore` shipped without container files. Story 1.6 owns containerization.
