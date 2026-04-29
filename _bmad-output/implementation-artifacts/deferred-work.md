# Deferred Work

## Deferred from: code review of story-1-2 (2026-04-29)

- **`PRAGMA user_version` int cast / docstring** — current f-string is safe due to `\d{4}` regex, but a defensive `int()` cast or comment documenting the invariant would help future readers when the regex inevitably broadens.
- **Migration body PRAGMA user_version validation** — hypothetical: a migration file containing its own `PRAGMA user_version = N` would corrupt the runner's bookkeeping. We control all migration files, so this is a foot-gun for future maintainers, not a current bug.

## Deferred from: code review of story-1-1 (2026-04-29)

- **Vite scaffolding cleanup** — App.tsx demo JSX, App.css demo styles, index.css demo, frontend/README.md verbatim Vite template. Story 1.5 owns the real `<App>` and view shells.
- **External anchors missing `rel="noopener noreferrer"`** — 6 occurrences in `frontend/src/App.tsx`. Anchors will be removed when Story 1.5 replaces demo content.
- **Architecture seam test hardening** — NFR-A1 regex evades f-strings/comments/`cursor.execute`/non-`sqlite3` drivers; NFR-A2 misses `async def`, classes, lambdas, naming synonyms; NFR-A5 misses case variants and f-strings; `.pyi` files not scanned. Harden incrementally as Stories 1.2–1.6 add real code; vacuous-pass authorized by Dev Notes for now.
- **`load_dotenv()` and `cors_origins()` evaluated at module import** — breaks test isolation. Move to lazy / app-factory pattern when Story 1.4 lands integration tests that need env override.
- **No `Dockerfile` or `docker-compose.yml`** — `.dockerignore` shipped without container files. Story 1.6 owns containerization.
