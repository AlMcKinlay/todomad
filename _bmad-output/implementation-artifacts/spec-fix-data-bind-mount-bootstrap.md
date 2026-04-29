---
title: 'Fix bind-mount bootstrap: track empty data/ directory in git'
type: 'bugfix'
created: '2026-04-29'
status: 'done'
baseline_commit: '5fdf5e4035e334e9023bf0e4fe4ca4c5cde913c6'
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** First-time `docker compose up --build` from a clean `git clone` fails on macOS/Windows hosts (Rancher Desktop, Docker Desktop) with `error while creating mount source path '/path/to/data': chown ... permission denied`. The `./data:/data` bind mount expects the host directory to exist; on Linux the daemon auto-creates it, but Desktop runtimes don't. Story 1.6's compose comment documents the workaround (`mkdir -p data` before first `up`) but operators still hit the wall.

**Approach:** Track an empty `data/` directory in git via a `.gitkeep` marker so the directory exists immediately after `git clone`. Update `.gitignore` to keep ignoring the directory's contents (SQLite DB, settings JSON) but allow the marker through. Remove the now-stale `mkdir -p data` warning from `docker-compose.yml`.

## Boundaries & Constraints

**Always:**
- Keep ignoring all `*.db`, `*.sqlite`, `*.sqlite3`, and `settings.json` runtime artifacts under `data/`. The directory becomes git-tracked, but its contents must remain ignored.
- Preserve the existing `data/` rule's intent: dev workstations, CI runs, and operator deployments must not accidentally commit a populated SQLite database.
- The fix lives in repo configuration only (`.gitignore`, a `.gitkeep` placeholder, a compose-comment update). Do not touch the Dockerfile, do not touch any Python or TypeScript source.

**Ask First:**
- If the dev would prefer an alternative approach (Makefile wrapper, shell script, README quickstart), surface options before committing the gitkeep approach. The scope/intent statement above is the recommended path; alternatives are decisions the human owns.

**Never:**
- Do not commit a real `data/todomad.db` or any populated SQLite file.
- Do not switch from a bind mount to a named volume — the V1 architecture pins a host bind mount specifically so operators can `cp ./data/todomad.db` for backup (NFR-R1/R2 stance).
- Do not remove the comment block in `docker-compose.yml` documenting the bind-mount semantics; only the now-stale "run `mkdir -p data` before first `up`" sentence is deleted.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Fresh `git clone` on macOS Rancher Desktop | `data/` exists from clone (via `.gitkeep`) | `docker compose up --build` succeeds; daemon mounts existing dir | N/A |
| Fresh `git clone` on Linux | `data/` exists from clone | `docker compose up --build` succeeds; behaviour unchanged from before fix | N/A |
| Operator deletes `data/` and re-runs | `data/` missing on host | `docker compose up` fails with the same permission-denied error | Document the prereq in compose comment as a fallback for this case |
| Runtime writes `data/todomad.db` | DB file inside tracked dir | `git status` does NOT list `data/todomad.db` (still ignored) | N/A |
| Operator stages `data/.gitkeep` | Marker exists, intentional | `git status` lists it (clean intent — file IS tracked) | N/A |
| Operator stages `data/some-export.json` | Random new file inside data/ | `git status` does NOT list it (covered by `data/*` glob + only `.gitkeep` exception) | N/A |

</frozen-after-approval>

## Code Map

- `.gitignore` -- swap `data/` rule for `data/*` + `!data/.gitkeep` so the directory becomes tracked but contents stay ignored.
- `data/.gitkeep` -- new empty marker file; its purpose is to make the directory exist post-clone.
- `docker-compose.yml` -- delete the stale `NOTE: ... Run mkdir -p data before the first docker compose up` line; the directory now exists by virtue of being checked in.

## Tasks & Acceptance

**Execution:**
- [x] `.gitignore` -- replace the line `data/` with the two-line pair `data/*` + `!data/.gitkeep` (preserves the section header comment) -- contents stay ignored, marker is tracked.
- [x] `data/.gitkeep` -- create as an empty file -- forces the directory to exist post-clone so the bind mount has its source path.
- [x] `docker-compose.yml` -- remove the three-line `NOTE:` block under the `volumes:` entry that tells operators to run `mkdir -p data`; keep the surrounding "persistence boundary" comment -- the prereq is now self-resolving.

**Acceptance Criteria:**
- Given a fresh `git clone` on a host without Linux daemon auto-create semantics, when the operator runs `docker compose up --build` from the repo root, then the build and container start succeed without a manual `mkdir` step.
- Given runtime activity that writes `data/todomad.db` and `data/settings.json`, when the operator runs `git status`, then neither file is listed as a tracked or untracked change.
- Given the existing `chmod 777` workaround from Story 1.6's debug log, when the fix lands, then operators on a fresh clone do NOT need to run `chmod` either (the previous code-review pass already addressed UID mapping via `user:` in compose).
- Given a `git clone` of the post-fix tree, when the operator inspects the repo, then `data/.gitkeep` exists and is the only tracked file under `data/`.

## Verification

**Commands:**
- `git ls-files data/` -- expected: outputs `data/.gitkeep` and nothing else.
- `git status --porcelain` after a `docker compose up --build && docker compose down` cycle -- expected: empty output (no DB or settings files tracked or untracked).
- `rm -rf data && git checkout data && docker compose up --build` from a fresh-state shell -- expected: container builds and boots without `chown ... permission denied`.

**Manual checks (if no CLI):**
- Open `.gitignore` and confirm the section header `# Application data (SQLite DB, settings JSON)` is preserved with `data/*` and `!data/.gitkeep` underneath.
- Open `docker-compose.yml` and confirm the `NOTE:` mkdir prereq is gone, but the "persistence boundary" comment remains.

## Suggested Review Order

- The rule swap that does the actual work — replace single-line `data/` with `data/*` + `!data/.gitkeep` exception. Ignore intent for runtime contents preserved.
  [`.gitignore:1`](../../.gitignore#L1)

- The marker file whose presence in `git ls-files` makes a fresh clone produce the bind-mount source path. Zero bytes, single purpose.
  [`data/.gitkeep`](../../data/.gitkeep)

- Compose comment refreshed to explain the gitkeep mechanism. The persistence-boundary line is preserved per the Never boundary.
  [`docker-compose.yml:18`](../../docker-compose.yml#L18)
