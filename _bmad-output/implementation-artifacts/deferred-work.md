# Deferred Work

## Deferred from: code review of story-1-6 (2026-04-29)

- **SQLite over virtualized bind mounts on macOS/Windows hosts** — `docker-compose.yml:11-13` — Docker Desktop and Rancher Desktop use virtualized filesystems (gRPC FUSE / virtiofs / 9p) for bind mounts on non-Linux hosts. SQLite has documented file-locking issues over these layers (`SQLITE_BUSY` under concurrent reads/writes; flock semantics differ from native ext4/APFS). V1 single-user / single-process is unlikely to hit it, but a second `docker compose run` against the same `./data:/data` volume — or a future story that introduces a worker process — will misbehave. Document the constraint when we get closer to multi-process or backup workflows.

## Deferred from: code review of story-1-5 (2026-04-29)

- **Architecture seam regex is bypassable on FE side (mirrors BE limitation)** — `frontend/src/architecture.test.ts:14-18` uses `["']` quote-only matching; backtick template literals (`` `morning only` ``), JSX text content (`<span>morning only</span>`), and string-concatenation forms (`'morning ' + 'only'`) all evade detection. Mirrors the open Story-1.1 deferred-work item "Architecture seam test hardening" — harden FE and BE together when the project does a hardening pass.
- **`api.ts` does not try/catch `response.json()` and renders unbounded error bodies raw** — `frontend/src/api.ts:67-69, 88, 96` calls `response.json()` without guarding `SyntaxError`, and `ApiError.body` is rendered into `<div role="alert">{error}</div>` without truncation. V1 stance is single-user, loopback, controlled BE — corp-portal HTML responses or massive error pages are unlikely. Defense-in-depth: wrap each `.json()` in try/catch yielding `ApiError(status, 'malformed JSON')`, and truncate `error.body` to ~500 chars before rendering.
- **iPad in landscape misclassifies as `'desktop'`** — `frontend/src/context.ts:32` — modern iPadOS UA strings masquerade as Mac (no `iPad`/`Mobile` token) and landscape viewport ≥768 fails the `<768` check, so a touch tablet flunks both signals despite FR29's intent. Story 3.1's demo controls give a transient override; Story 4.1's settings persistence will give a durable override. Only flag as a real bug if the iPad case becomes a primary user device.

## Deferred from: code review of story-1-4 (2026-04-29)

- **PATCH cannot clear nullable fields via `{"start_date": null}`** — `payload.model_dump(exclude_none=True)` filters None values out of the update set, and the `model_validator` rejects all-None bodies as 422 ("no fields to update"). A client sending `{"start_date": null}` to clear `start_date` therefore gets either silent drop or a confusing 422. Acceptable V1 limitation per story Dev Notes "Anti-patterns" section. If FE in Story 1.5+ needs null-clears, migrate the PATCH handler to `payload.model_dump(exclude_unset=True)` and have clients omit fields they don't want to change. (`backend/src/todomad/api/tasks.py:74`)
- **Predicate `date.fromisoformat` raises on legacy malformed `start_date` rows** — Story 1.4 closes API-boundary validation, but pre-existing rows in the DB (or rows inserted via direct SQL during tests/migrations) bypass the check. SQLite column has no CHECK constraint. A single corrupted row would 500 the entire `GET /api/tasks` response. Defense-in-depth options: try/except inside the list-endpoint annotation loop (skip or surface a sentinel chip), OR add a CHECK constraint via a future migration. (`backend/src/todomad/domain/predicate.py:32`)

## Deferred from: code review of story-1-3 (2026-04-29)

- ~~**Malformed/empty `start_date` string crashes the predicate path**~~ — **CLOSED by Story 1.4** (API-boundary `field_validator` on `TaskCreate`/`TaskUpdate` now 422s bad ISO dates; covered by `test_post_rejects_malformed_start_date` and `test_patch_rejects_malformed_start_date`).
- **Evening time-window cliff at 23:00–23:59** — `TIME_WINDOWS["evening"] = (18, 23)` (`models.py:21`, Story 1.2) plus `start_h <= now_hour < end_h` semantics means 23:00–23:59 evening tasks render with `"evening only"` chip even though 23:30 is colloquially evening. Pre-existing PRD/Story 1.2 concern — confirm whether evening should be `(18, 24)`.
- ~~**Request-side `device="any"` mishandled**~~ — **CLOSED by Story 1.4** (`RequestDevice = Literal["phone", "desktop"]` excludes `"any"` at the GET handler signature; covered by `test_get_rejects_device_any`).
- ~~**`now: datetime` accepts tz-aware values silently**~~ — **CLOSED by Story 1.4** (`_naive_now` Depends raises 422 when `now.tzinfo is not None`; covered by `test_get_rejects_tz_aware_now_with_z_suffix` and `test_get_rejects_tz_aware_now_with_offset`).
- **FR14 source-grep regex evadable** — `test_predicate.py` checks for literal `datetime.now(`, `time.time(`, etc. Aliased imports (`import datetime as dt; dt.now()`) bypass it. Architecture seam test catches actual function-leakage (NFR-A2); tightening this regex is low value but not zero.

## Deferred from: code review of story-1-2 (2026-04-29)

- **`PRAGMA user_version` int cast / docstring** — current f-string is safe due to `\d{4}` regex, but a defensive `int()` cast or comment documenting the invariant would help future readers when the regex inevitably broadens.
- **Migration body PRAGMA user_version validation** — hypothetical: a migration file containing its own `PRAGMA user_version = N` would corrupt the runner's bookkeeping. We control all migration files, so this is a foot-gun for future maintainers, not a current bug.

## Deferred from: code review of story-1-1 (2026-04-29)

- **Vite scaffolding cleanup** — App.tsx demo JSX, App.css demo styles, index.css demo, frontend/README.md verbatim Vite template. Story 1.5 owns the real `<App>` and view shells.
- **External anchors missing `rel="noopener noreferrer"`** — 6 occurrences in `frontend/src/App.tsx`. Anchors will be removed when Story 1.5 replaces demo content.
- **Architecture seam test hardening** — NFR-A1 regex evades f-strings/comments/`cursor.execute`/non-`sqlite3` drivers; NFR-A2 misses `async def`, classes, lambdas, naming synonyms; NFR-A5 misses case variants and f-strings; `.pyi` files not scanned. Harden incrementally as Stories 1.2–1.6 add real code; vacuous-pass authorized by Dev Notes for now.
- **`load_dotenv()` and `cors_origins()` evaluated at module import** — partially addressed by Story 1.4's lifespan pattern (migrations no longer run at import); `cors_origins()` is still read at app construction, but tests bypass CORS entirely so the Story-1.1 concern is mostly closed. Revisit only if a test needs to override CORS origins.
- ~~**No `Dockerfile` or `docker-compose.yml`**~~ — **CLOSED by Story 1.6** (multi-stage `Dockerfile` at repo root + `docker-compose.yml`; `docker compose up --build` from a clean checkout boots the container, migrates the DB, serves the React app at `/`, and tasks persist across `docker compose down`/`up` via the `./data:/data` volume mount).
