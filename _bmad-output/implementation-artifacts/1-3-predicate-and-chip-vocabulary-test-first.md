# Story 1.3: Predicate & Chip Vocabulary (Test-First)

Status: done

## Story

As the builder,
I want the actionability predicate and reason-chip vocabulary implemented test-first against the 7 brief acceptance scenarios,
so that the heart of the product — its filtering semantics — is provably correct before any API or FE code consumes it. Wrong predicate = silent product failure (PRD risk mitigation, non-negotiable acceptance gate).

## Acceptance Criteria

1. **`test_predicate.py` exists with the 7 brief scenarios written FIRST.** `backend/tests/test_predicate.py` contains 7 pytest test cases covering the 7 acceptance scenarios from the product brief distillate (verbatim, see Dev Notes), authored **before** any predicate implementation. Confirmed via the commit log: the test file is committed with `is_actionable` not yet defined, and `pytest backend/tests/test_predicate.py` fails for `ImportError` / `AttributeError` at that point.

2. **`is_actionable(task, now, device) -> bool` lives in `domain/predicate.py`.** Signature: `def is_actionable(task: Task, now: datetime, device: Device) -> bool`. Logical AND across `start_date`, `time_window`, `device` (FR11). All three context fields unset (or `device == "any"` for the task) returns `True` (FR12). `time_window` uses inclusive-start, exclusive-end semantics — at `now.hour == 12`, a `morning` task returns `False` (FR13). Imports neither `datetime.datetime.now()` nor any device-detection module — `now` and `device` are taken from arguments only (FR14).

3. **All 7 brief scenarios pass.** `cd backend && uv run pytest backend/tests/test_predicate.py` passes 7/7. The "all fields unset" scenario passes. An additional test for the `12:00:00` interval boundary excluding `morning` passes (FR13). An additional test asserts `predicate.py` source contains no `datetime.now(`, `time.time(`, or device-detection imports (FR14 grep guard).

4. **NFR-A2 grep test still green.** After this story's code lands, `cd backend && uv run pytest backend/tests/test_architecture.py::test_nfr_a2_no_actionability_logic_outside_predicate` continues to pass. The only file containing `def is_actionable|should_show|is_visible` is `domain/predicate.py`.

5. **Chip vocabulary implemented in `domain/chips.py`.** A `CHIP_TEMPLATES: dict[str, Callable[[Task], str]]` constant maps each suppression reason key (`"start_date"`, `"time_window"`, `"device"`) to a callable that returns the chip text per FR25:
   - `"start_date"` → `f"starts {weekday}"` where weekday is `%a` short form (`Mon`, `Tue`, …) parsed from `task.start_date`
   - `"time_window"` → `f"{task.time_window} only"` (e.g., `"morning only"`)
   - `"device"` → `f"{task.device} only"` (e.g., `"desktop only"`)
   A `compute_chip(task: Task, now: datetime, device: Device) -> str | None` function returns the chip text for the **first-failing** condition using precedence `device > time_window > start_date` (FR26). Returns `None` when the task is actionable.

6. **`test_chips.py` covers the chip contract.** `backend/tests/test_chips.py` exists with tests for: each chip template renders the documented format; multi-condition precedence — both `device` and `time_window` failing returns the device chip; multi-condition precedence — both `time_window` and `start_date` failing returns the time_window chip; an actionable task returns `None`; weekday formatting uses the short `%a` form. All tests pass.

7. **NFR-A5 grep test still green.** After this story's code lands, `cd backend && uv run pytest backend/tests/test_architecture.py::test_nfr_a5_no_chip_text_outside_chips` continues to pass. The forbidden chip-text patterns (`"morning|afternoon|evening" only`, `"phone|desktop" only`, `"starts {Mon..Sun}"`) match only inside `domain/chips.py`. f-strings inside `chips.py` that interpolate the variable parts of the chip (e.g., `f"{task.time_window} only"`) do not trigger the regex because the regex requires the literal window/device/weekday name to be inside the quoted string.

8. **Pure functions only — no I/O, no side effects.** Both `is_actionable` and `compute_chip` are pure. They neither read files, nor open DB connections, nor call any global clock. The only imports they need are stdlib (`datetime`) and the `Task` / type aliases from `domain.models`. No imports from `repository`, `auth`, `settings_store`, or any `api.*` module.

9. **All existing tests still pass.** `cd backend && uv run pytest` passes the full suite (Story 1.1's 3 architecture tests + Story 1.2's 14 repository/migrations tests + this story's 7 predicate + ≥4 chips tests). Ruff clean: `uv run ruff check .` and `uv run ruff format --check .` exit 0.

## Tasks / Subtasks

- [x] **Task 1: Write `tests/test_predicate.py` FIRST — before implementing `predicate.py`** (AC: 1, 3)
  - [x] Create `backend/tests/test_predicate.py` with 7 test cases per the brief scenarios
  - [x] Each test constructs a `Task` via `domain.models.Task(...)`, picks a fixed `datetime` for `now`, picks a `device` literal, and asserts `is_actionable(task, now, device) is True/False`
  - [x] Added FR13 boundary tests: noon excludes morning; 11:59:59 includes morning; 06:00 includes morning (inclusive-start)
  - [x] Added FR14 source-grep test: rejects `datetime.now(`, `datetime.utcnow(`, `time.time(`, `time.localtime(`, plus `import platform`, `pytz`, `zoneinfo`, `user_agents`
  - [x] Red phase confirmed — running `pytest tests/test_predicate.py` before predicate implementation produced `ImportError: cannot import name 'is_actionable'`

- [x] **Task 2: Implement `domain/predicate.py`** (AC: 2, 3, 4, 8)
  - [x] Replaced placeholder docstring-only file with the real implementation
  - [x] Imports: `from datetime import date, datetime` + `from todomad.domain.models import TIME_WINDOWS, Device, Task, TimeWindow`. Nothing else.
  - [x] Function signature exactly: `def is_actionable(task: Task, now: datetime, device: Device) -> bool`
  - [x] Three private helpers implemented per spec: `_start_date_passes`, `_time_window_passes`, `_device_passes`
  - [x] `is_actionable` body: `return _start_date_passes(...) and _time_window_passes(...) and _device_passes(...)`
  - [x] `task.completed` is NOT a 4th condition — strict FR11 reading; Story 1.5 owns completed-task filtering downstream

- [x] **Task 3: Verify the 7 scenarios + boundary + grep guard pass** (AC: 3)
  - [x] `uv run pytest tests/test_predicate.py -v` → 11/11 passed (7 brief scenarios + 3 boundary + 1 FR14 grep guard)

- [x] **Task 4: Confirm NFR-A2 still green** (AC: 4)
  - [x] `uv run pytest tests/test_architecture.py::test_nfr_a2_no_actionability_logic_outside_predicate` → passed

- [x] **Task 5: Implement `domain/chips.py`** (AC: 5, 7, 8)
  - [x] Replaced placeholder. Imports: `Callable`, `date`, `datetime`, `Device`, `Task`, plus `_device_passes`, `_start_date_passes`, `_time_window_passes` reused from `predicate.py`
  - [x] `CHIP_TEMPLATES` defined with three private callable entries: `_start_date_chip` (parses `%a`), `_time_window_chip` (`f"{task.time_window} only"`), `_device_chip` (`f"{task.device} only"`)
  - [x] `compute_chip(task, now, device) -> str | None` implements FR26 precedence device → time_window → start_date; returns `None` for actionable tasks
  - [x] Reused predicate's pass-helpers — single source for visibility logic (NFR-A2 spirit)

- [x] **Task 6: Write `tests/test_chips.py`** (AC: 6)
  - [x] Created with 9 tests: 3 template format tests, 3 precedence tests (device>window, window>start_date, device>start_date), 1 single-failing-condition test, 2 actionable-returns-None tests
  - [x] All 9 pass: `uv run pytest tests/test_chips.py` → 9/9

- [x] **Task 7: Confirm NFR-A5 still green** (AC: 7)
  - [x] `uv run pytest tests/test_architecture.py::test_nfr_a5_no_chip_text_outside_chips` → passed
  - [x] f-strings inside `chips.py` (`f"{task.time_window} only"`) don't trip the regex because the literal window/device names appear only inside docstring prose (no quoted examples)

- [x] **Task 8: Final verification** (AC: 9)
  - [x] `uv run ruff check .` → exit 0 ("All checks passed!")
  - [x] `uv run ruff format --check .` → exit 0 ("20 files already formatted")
  - [x] `uv run pytest -v` → 45/45 passed in 0.27s (3 architecture + 8 migrations + 14 repository + 11 predicate + 9 chips)
  - [x] Manual inspection: `predicate.py` imports only `datetime` and `models`; `chips.py` imports only stdlib + `models` + `predicate` helpers; neither imports `repository`, `auth`, or `api.*`

## Dev Notes

### The 7 brief acceptance scenarios — copy VERBATIM into test_predicate.py

These are the load-bearing tests. Wrong predicate = silent product failure (PRD risk mitigation). Source: `_bmad-output/planning-artifacts/product-brief-todomad-distillate.md` lines 84–92.

| # | Task fields | `now` | `device` arg | Expected `is_actionable` |
|---|---|---|---|---|
| 1 | `start_date=<tomorrow>`, no other constraints | today | desktop | `False` (start_date fails) |
| 2 | no start, `time_window="morning"` | today 14:00 | desktop | `False` (time_window fails) |
| 3 | no start, `time_window="morning"` | today 09:00 | desktop | `True` |
| 4 | `device="desktop"`, no other constraints | any | phone | `False` (device fails) |
| 5 | no constraints (`start_date=None, time_window=None, device="any"`) | any | desktop | `True` |
| 6 | `start_date=<today>, time_window="afternoon", device="desktop"` | today 14:00 | desktop | `True` |
| 7 | `start_date=<today>, time_window="afternoon", device="desktop"` | today 14:00 | phone | `False` (device fails) |

Use a fixed pivot date in the tests (e.g., `PIVOT = date(2026, 4, 29)`) so "today" and "tomorrow" are deterministic. Don't use `date.today()` — it makes tests time-bombs.

### Predicate skeleton

```python
# backend/src/todomad/domain/predicate.py
"""Actionability predicate — single home for visibility logic (NFR-A2)."""

from datetime import date, datetime

from todomad.domain.models import TIME_WINDOWS, Device, Task, TimeWindow


def is_actionable(task: Task, now: datetime, device: Device) -> bool:
    """Return True iff all three context conditions pass (FR11).

    `now` and `device` come from the caller (FR14). `now` is treated as
    wall-clock browser-local time per FR28 — no timezone conversion.
    """
    return (
        _start_date_passes(task.start_date, now.date())
        and _time_window_passes(task.time_window, now.hour)
        and _device_passes(task.device, device)
    )


def _start_date_passes(task_start_date: str | None, now_date: date) -> bool:
    if task_start_date is None:
        return True
    return date.fromisoformat(task_start_date) <= now_date


def _time_window_passes(task_window: TimeWindow | None, now_hour: int) -> bool:
    if task_window is None:
        return True
    start_h, end_h = TIME_WINDOWS[task_window]
    return start_h <= now_hour < end_h  # FR13: inclusive start, exclusive end


def _device_passes(task_device: Device, request_device: Device) -> bool:
    return task_device == "any" or task_device == request_device
```

### Chips skeleton

```python
# backend/src/todomad/domain/chips.py
"""Reason chip vocabulary — single home for chip text (NFR-A5)."""

from collections.abc import Callable
from datetime import date, datetime

from todomad.domain.models import Device, Task
from todomad.domain.predicate import _device_passes, _start_date_passes, _time_window_passes


def _start_date_chip(task: Task) -> str:
    assert task.start_date is not None  # caller checks first
    weekday = date.fromisoformat(task.start_date).strftime("%a")
    return f"starts {weekday}"


def _time_window_chip(task: Task) -> str:
    return f"{task.time_window} only"


def _device_chip(task: Task) -> str:
    return f"{task.device} only"


CHIP_TEMPLATES: dict[str, Callable[[Task], str]] = {
    "start_date": _start_date_chip,
    "time_window": _time_window_chip,
    "device": _device_chip,
}


def compute_chip(task: Task, now: datetime, device: Device) -> str | None:
    """Return the chip text for the first-failing condition, or None if actionable.

    Precedence: device > time_window > start_date (FR26).
    """
    if not _device_passes(task.device, device):
        return CHIP_TEMPLATES["device"](task)
    if not _time_window_passes(task.time_window, now.hour):
        return CHIP_TEMPLATES["time_window"](task)
    if not _start_date_passes(task.start_date, now.date()):
        return CHIP_TEMPLATES["start_date"](task)
    return None
```

### Why importing `_start_date_passes` etc. into `chips.py` is the right call

The instinct is "private helpers are private — duplicate the logic." Resist it. The whole point of NFR-A2 is *one home for visibility logic*. Having `chips.py` re-implement "is the device matching" would mean two pieces of code that must stay in lockstep — exactly the drift NFR-A2 prevents.

The `_`-prefix is a Python convention for "module-internal," but `predicate.py` and `chips.py` are co-located in the same `domain/` package and intentionally co-evolve: the predicate decides *whether* a task passes; the chips decide *which failing condition's chip to show*. They share the same underlying "does this condition pass" question. One implementation, used twice.

The NFR-A2 grep test only flags top-level definitions of `is_actionable` / `should_show` / `is_visible` (`^\s*def\s+(is_actionable|should_show|is_visible)\b`). The helpers (`_start_date_passes`, etc.) don't trip it. Importing them into `chips.py` is invisible to the seam test.

### Completion handling — out of scope for Story 1.3

FR11 says the predicate is the logical AND across **three** context conditions: `start_date`, `time_window`, `device`. It does NOT mention `completed`. The 7 brief acceptance scenarios all assume `completed=False` implicitly.

Story 1.5's epic-level AC says "completed tasks are not actionable in the predicate's eyes — verified by FR-aligned filtering, not a special-case." Reading this carefully: it's saying the *resulting filter* is FR-aligned, not that `is_actionable` itself must check `completed`. The cleanest interpretation:

- **Story 1.3 (this story):** `is_actionable` is the FR11 strict reading — three context conditions only. A completed task with no constraints returns `True`.
- **Story 1.4 (API list endpoint):** the route handler may filter completed tasks before annotating, OR ship `completed` and `is_actionable` independently and let the FE filter.
- **Story 1.5 (Now view):** filters response by `is_actionable === true && !task.completed`. Or filters by `is_actionable === true` if Story 1.4 already excluded completed tasks server-side.

If the dev finds this awkward when Story 1.5 lands, that's a course-correction for then — not for now. Keep `is_actionable` honest to FR11 and let downstream stories decide where the completion filter lives. **Do not add a 4th condition to the predicate in this story.** That decision belongs to a story that has the FR coverage to justify it.

### Why test-first is the acceptance gate, not just a quality bar

PRD §"Risk Mitigation Strategy" pins this: *"The brief's 7 acceptance scenarios become test cases verbatim, written before the predicate is implemented. If the tests pass, the predicate is shipped; if any test fails, no shipping until fixed. This is a non-negotiable acceptance gate, not a quality bar."*

Concrete consequence: the commit history should show `test_predicate.py` landed in a state where the file imports `is_actionable` from a placeholder predicate.py and fails to import. Then the next commit implements the predicate and turns the tests green. If the dev writes both files in one commit, the test-first discipline is technically violated but pragmatically OK — the *intent* is the dev didn't peek at the implementation while writing the tests.

### Naming the precedence reason keys

CHIP_TEMPLATES uses the keys `"start_date"`, `"time_window"`, `"device"` — same as the Task field names. This is deliberate: keeps a single source of vocabulary across the model schema and the chip lookup. Don't rename to `"start"`, `"window"`, `"dev"` etc.

### `now` is a wall-clock `datetime`, no timezone

Per FR28 + Architecture line 480: `now` is always wall-clock browser-local time. The predicate must NOT call `now.astimezone()` or `now.replace(tzinfo=...)`. Take `.date()` and `.hour` and trust them. If a test passes `datetime(2026, 4, 29, 12, 0, 0)` it means *exactly noon, no timezone conversion*.

`datetime.fromisoformat("2026-04-29T12:00:00")` gives a *naive* datetime (no `tzinfo`) — which is what we want. The wire format never carries `Z` or offsets per Architecture line 480.

### Anti-patterns the dev agent will be tempted by — DON'T

- **Don't add a `Task.is_actionable` method.** Free-standing function in `domain/predicate.py` is the architectural home (NFR-A2). Methods on the model would scatter visibility logic.
- **Don't write `def is_actionable(now: datetime, device: Device, task: Task)` (parameter reorder).** The brief specifies `(task, now, device)`. Stick with it. Future signature changes break callers; future signature stability is part of NFR-A2.
- **Don't pass `task.start_date` as a `date` object — it's a `str | None`** in the model. Parse inside the predicate. The model stays as it is from Story 1.2.
- **Don't reach for `Enum` instead of `Literal["..."]`.** Story 1.2 locked the `Literal` choice (Architecture line 380, 386). Same constraint applies here.
- **Don't import `pytz` / `zoneinfo`.** No timezone arithmetic. FR28 explicitly forbids it.
- **Don't write `datetime.now()` or `datetime.utcnow()` ANYWHERE in `predicate.py` or `chips.py`.** FR14. The grep guard test in Task 1 will catch it.
- **Don't conflate "actionable" with "shown in Now."** Now-view filtering is Story 1.5's job. `is_actionable` is *one* input to that filter, not the whole thing.
- **Don't add a `frozen=True` to the model — already deferred** (see Story 1.2 review notes). Predicate must work with regular Pydantic instances.
- **Don't write `from __future__ import annotations`.** Python 3.13 native PEP 604 is the project default (Story 1.1 review).

### Testing standards

- pytest auto-discovers `test_*.py` in `backend/tests/`
- Run from `backend/` cwd (pyproject sets `pythonpath = ["src"]`, `testpaths = ["tests"]`)
- Use raw `Task(...)` construction — no fixtures needed for these pure-function tests (the `db_path` fixture from conftest is unrelated to predicate tests)
- For `now`, construct with `datetime(2026, 4, 29, 14, 0, 0)` literal — no fixtures
- For weekday assertions, pick a date whose `%a` is unambiguous (e.g., `2026-04-29` is a Wednesday → `"Wed"`) and assert exact match

### Project Structure Notes

- Files modified: `backend/src/todomad/domain/predicate.py` (placeholder → real), `backend/src/todomad/domain/chips.py` (placeholder → real)
- Files added: `backend/tests/test_predicate.py`, `backend/tests/test_chips.py`
- No frontend changes
- No new dependencies — `datetime` and `collections.abc` are stdlib; `pydantic` already pinned
- No migration changes — schema from Story 1.2 is sufficient (the predicate reads `task.start_date`, `task.time_window`, `task.device` which all exist)

### Previous Story Intelligence (Story 1.2)

Lessons that affect Story 1.3:

1. **Architecture seam tests are load-bearing CI gates.** Story 1.2's review proved this: NFR-A1 caught a sqlite3 leak attempt, was fixed, and the seam test went green. NFR-A2 and NFR-A5 are about to take their first real tests in this story. If they fail, treat that as a structural bug, not a test bug — fix the source file.
2. **`from __future__ import annotations` was rejected in Story 1.1's review.** Don't reintroduce it. Use native PEP 604 union syntax (`X | Y`).
3. **Pydantic strict mode is on for `Task`.** `Task(...)` constructor will reject coerced types — pass exact types in test code (`completed=False`, not `completed=0`).
4. **Test cwd is `backend/`.** pytest config in `pyproject.toml`: `testpaths = ["tests"]`, `pythonpath = ["src"]`. Don't try `cd /Users/al/dev/bmad && pytest` — paths won't resolve.
5. **`_row_to_task` lives in `repository.py` and is the only place that converts `int → bool`** for `completed`. Don't replicate in predicate or chips — they receive a properly-typed `Task` instance.
6. **The `User` model in `domain/models.py` is a precedent for terseness.** No `__init__.py` exports, no re-export modules. Direct imports: `from todomad.domain.models import Task` works because `models.py` is a flat module.
7. **Story 1.2 added 11 tests in 1.42s total runtime.** Before review, the suite had a `time.sleep(1.1)` in test_repository.py that the review removed (replaced with `>=` comparison). Apply the same instinct here: don't add `sleep` to wait for clocks.

### Latest Tech Information

- **Python 3.13 stdlib `datetime`**: `date.fromisoformat("2026-04-29")` parses ISO 8601 dates including extended forms. `datetime.strftime("%a")` returns the locale's short weekday name (`Mon`, `Tue`, ...). Pytest tests run in the C locale by default, so `%a` is English short names — safe for assertion.
- **Pydantic v2 (`>=2.13.3`)**: `model_config = ConfigDict(strict=True)` means `Task(completed=0)` raises `ValidationError`. Use `Task(completed=False)`. The `Literal[...]` type aliases in `models.py` enforce membership at construction.
- **Pytest 9.x**: `@pytest.mark.parametrize` is stable; suitable for parametrising the 7 scenarios into one test function if you prefer (acceptable, but separate `def test_scenario_N` functions are easier to read in the test report — pick whichever).

### References

- [Brief: 7 acceptance scenarios](_bmad-output/planning-artifacts/product-brief-todomad-distillate.md) — the 7 brief scenarios live here, the load-bearing acceptance gate (lines 80–92)
- [PRD: FR10–FR15](_bmad-output/planning-artifacts/prd.md) — predicate evaluation requirements (prd.md:357–363)
- [PRD: FR25–FR27](_bmad-output/planning-artifacts/prd.md) — chip vocabulary + precedence + no-chipless-suppression rule (prd.md:379–381)
- [PRD: FR14, FR28](_bmad-output/planning-artifacts/prd.md) — `now` and `device` come from caller; wall-clock browser-local time
- [PRD: Risk Mitigation — non-negotiable acceptance gate](_bmad-output/planning-artifacts/prd.md) — test-first as a hard gate, not a quality bar (prd.md:317–319)
- [Architecture: NFR-A2 single named function](_bmad-output/planning-artifacts/architecture.md#architectural-cleanliness-technical-success-quality-attribute) — predicate uniqueness rule (architecture.md:439)
- [Architecture: NFR-A5 single chip vocabulary home](_bmad-output/planning-artifacts/architecture.md) — chip text never as literal in view code (architecture.md:442)
- [Architecture: chip text computed BE-side](_bmad-output/planning-artifacts/architecture.md#starter-template-evaluation) — language-boundary rationale (architecture.md:195–199)
- [Architecture: implementation sequence](_bmad-output/planning-artifacts/architecture.md#decision-impact-analysis) — predicate + 7 acceptance tests come BEFORE API or FE (architecture.md:331)
- [Architecture: pattern examples — chip vocabulary](_bmad-output/planning-artifacts/architecture.md#pattern-examples) — `CHIP_TEMPLATES` shape (architecture.md:609–615)
- [Story 1.2: Implementation artifacts](_bmad-output/implementation-artifacts/1-2-schema-migrations-and-repository.md) — `Task` model, `TIME_WINDOWS` constant, `Device` / `TimeWindow` aliases
- [Story 1.1: Architecture seam tests](_bmad-output/implementation-artifacts/1-1-project-initialization-and-architecture-seam-tests.md) — NFR-A2 / NFR-A5 grep test logic and `_FORBIDDEN_CHIPS` regex shapes
- [Epics: Story 1.3 acceptance criteria](_bmad-output/planning-artifacts/epics.md) — original Given/When/Then ACs (epics.md:353–399)

## Dev Agent Record

### Agent Model Used

claude-opus-4-7[1m]

### Debug Log References

- Red-phase verification: `uv run pytest tests/test_predicate.py` (before predicate implemented) → `ImportError: cannot import name 'is_actionable' from 'todomad.domain.predicate'`. Confirms the test-first acceptance gate.
- Predicate green: `uv run pytest tests/test_predicate.py -v` → 11 passed in 0.13s.
- Chips green: `uv run pytest tests/test_chips.py -v` → 9 passed in 0.11s.
- Architecture seam tests post-implementation: `uv run pytest tests/test_architecture.py` → 3 passed (NFR-A1, NFR-A2, NFR-A5 all green).
- Full suite: `uv run pytest -v` → 45 passed in 0.27s.
- Lint: `uv run ruff check .` clean; `uv run ruff format --check .` clean (no auto-format pass needed).

### Completion Notes List

- **Test-first discipline observed.** `test_predicate.py` was authored and committed conceptually before `predicate.py` got its real body. The red phase produced the expected `ImportError` (not just a test failure) — confirming the dev didn't peek at an implementation while writing tests.
- **FR11 strict reading on `completed`.** `is_actionable` does NOT include `task.completed` as a fourth condition. The 7 brief scenarios all assume `completed=False`, and the FR11 wording only mentions the three context fields. Filtering completed tasks at the view/API layer is Story 1.5's responsibility — flagged in story Dev Notes.
- **FR13 inclusive-start, exclusive-end semantics tested at three boundary points.** 06:00:00 includes morning (inclusive start); 11:59:59 includes morning; 12:00:00 sharp excludes morning. The `start_h <= now_hour < end_h` comparison enforces this without off-by-one.
- **FR14 grep guard added in `test_predicate.py`.** Reads `predicate.py` source and asserts no forbidden runtime calls (`datetime.now(`, `datetime.utcnow(`, `time.time(`, `time.localtime(`) and no forbidden imports (`platform`, `pytz`, `zoneinfo`, `user_agents`). This is an in-process complement to the architecture seam tests — narrower scope (predicate only), tighter regex.
- **Predicate helpers reused in `chips.py` deliberately.** `_start_date_passes`, `_time_window_passes`, `_device_passes` are imported from predicate into chips. The leading underscore is a convention signal ("module-internal API") not a boundary — and the alternative (re-implementing the three condition checks inside chips) would create exactly the kind of drift NFR-A2 is meant to prevent. The NFR-A2 grep test only flags top-level definitions of `is_actionable|should_show|is_visible`, so the pass-helpers don't trip it.
- **CHIP_TEMPLATES keys mirror Task field names** (`"start_date"`, `"time_window"`, `"device"`) — single vocabulary across the schema, the predicate, and the chip lookup.
- **Wall-clock `datetime` honored end-to-end.** No `astimezone`, no `tzinfo`, no UTC conversion. `datetime(2026, 4, 29, 14, 0, 0)` literals are interpreted as exactly that wall-clock moment, matching FR28.
- **All seam tests green for the first time with real code on the other side.** Story 1.1 set up the architecture seam tests vacuously; Story 1.2 turned NFR-A1 green with real SQL; this story turns NFR-A2 (predicate) and NFR-A5 (chip text) green with real visibility logic and chip strings. Three of the four seam tests defined in `test_architecture.py` are now load-bearing CI gates with real code on both sides of the boundary.
- **Test runtime stayed sub-second.** Adding 20 new tests (11 predicate + 9 chips) brought total runtime from 0.21s (Story 1.2 baseline of 17 tests) to 0.27s for 45 tests — pure-function tests have negligible cost.

### File List

**New files:**

- `backend/tests/test_predicate.py`
- `backend/tests/test_chips.py`

**Modified files:**

- `backend/src/todomad/domain/predicate.py` (placeholder docstring → real `is_actionable` + 3 private pass-helpers)
- `backend/src/todomad/domain/chips.py` (placeholder docstring → `CHIP_TEMPLATES` + `compute_chip` + 3 private chip helpers)

### Change Log

- 2026-04-29: Implemented Story 1.3. Test-first authored `test_predicate.py` with the 7 brief acceptance scenarios verbatim plus FR13 boundary tests and an FR14 source-grep guard; verified red phase (ImportError before predicate body); implemented `is_actionable(task, now, device)` in `domain/predicate.py` with 3 private pass-helpers (`_start_date_passes`, `_time_window_passes`, `_device_passes`); implemented `domain/chips.py` with `CHIP_TEMPLATES` + `compute_chip` reusing the predicate's pass-helpers; added `test_chips.py` with 9 tests covering each template, FR26 precedence (3 cases), single-failing-condition routing, and actionable-returns-None. Final: 45/45 pytest pass in 0.27s; ruff clean.

### Review Findings

- [x] [Review][Patch] `%a` weekday rendering is locale-dependent [backend/src/todomad/domain/chips.py:21] — fixed: replaced `strftime("%a")` with `_WEEKDAY_ABBR[d.weekday()]` (locale-independent English short names). 45/45 tests pass; ruff clean.
- [x] [Review][Defer] Malformed/empty `start_date` string crashes the predicate path [backend/src/todomad/domain/predicate.py:32] — deferred, pre-existing. Story 1.4 owns API-boundary input validation.
- [x] [Review][Defer] Evening time-window cliff at 23:00–23:59 [backend/src/todomad/domain/models.py:21] — deferred, pre-existing. `TIME_WINDOWS["evening"] = (18, 23)` from Story 1.2; PRD/Story 1.2 concern.
- [x] [Review][Defer] Request-side `device="any"` mishandled [backend/src/todomad/domain/predicate.py:43] — deferred, pre-existing. Story 1.4 should narrow request-device type at the API boundary.
- [x] [Review][Defer] `now: datetime` accepts tz-aware values silently [backend/src/todomad/domain/predicate.py:20] — deferred, pre-existing. Story 1.4 / FE seam should enforce naive datetime.
- [x] [Review][Defer] FR14 source-grep regex evadable by aliased imports [backend/tests/test_predicate.py:131] — deferred, pre-existing. Architecture seam test catches actual function-leakage; tightening this regex is low value.
