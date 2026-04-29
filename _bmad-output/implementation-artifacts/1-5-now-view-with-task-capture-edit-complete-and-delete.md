# Story 1.5: Now View with Task Capture, Edit, Complete & Delete

Status: ready-for-dev

## Story

As the builder,
I want a working web frontend where I can capture tasks with three context fields and see only the actionable ones on the default Now view,
so that Journey 1 (the calm Tuesday) is fully realised end-to-end — the moment the empty Now view feels honest is the moment the product has landed.

## Acceptance Criteria

1. **`api.ts` is the single typed JSON client.** `frontend/src/api.ts` exports a `Task` type matching the BE Pydantic shape (snake_case keys, `T | null` for optional fields), a `TaskResponse` type extending `Task` with `is_actionable: boolean` and `reason_chip: string | null`, and typed functions: `fetchTasks(now: string, device: 'phone' | 'desktop'): Promise<TaskResponse[]>`, `createTask(payload: TaskCreate): Promise<Task>`, `updateTask(id: number, payload: TaskUpdate): Promise<Task>`, `deleteTask(id: number): Promise<void>`. All functions throw on non-2xx responses (FE error-handling contract). `api.ts` is the only frontend file that calls `fetch()` (verified by grep test in AC10).

2. **`context.ts` owns `now` and `device` computation.** `frontend/src/context.ts` exports `computeNow(): string` returning the browser's local time as an ISO 8601 wall-clock string with `T` separator and seconds, no `Z`, no offset (FR28). Exports `computeDevice(): 'phone' | 'desktop'` resolving device class via UA hint + viewport-width threshold (FR29). `context.ts` is the single source of truth for `now` and `device` — no other module computes them. Story 3.1 will extend with override hooks; this story sets the seam.

3. **`App.tsx` is the routed shell with `<ErrorBoundary>` at the root.** `frontend/src/App.tsx` defines the layout shell and React Router routes: `/` → `<NowView />`. Other routes (Upcoming, Settings, Demo) are owned by later stories — leave them out, do not add 404 routes that fall back to NowView (FR18 honest empty state philosophy applies at the route level too: don't pretend `/upcoming` works in this story). `frontend/src/components/ErrorBoundary.tsx` exists as a class component with `componentDidCatch` and renders a minimal "Something went wrong" inline message; `<ErrorBoundary>` wraps `<App>` (or the Routes element) at the root in `main.tsx`.

4. **NowView mounts, fetches, and filters by `is_actionable`.** `frontend/src/views/NowView.tsx` is a function component that, on mount, calls `api.fetchTasks(computeNow(), computeDevice())`. While the request is in flight, render a `loading` state (visually distinct from empty). When the response arrives, filter to tasks where `is_actionable === true && completed === false` and render them. When zero tasks are actionable, render an honest empty state — text like "Nothing actionable right now." — and **never** fall back to displaying all tasks or any non-actionable substitute (FR18). After every mutation (create, complete, delete, edit), re-fetch via `fetchTasks(computeNow(), computeDevice())` (page-load refresh model, FR20).

5. **`<TaskForm />` captures new tasks with three context fields.** `frontend/src/components/TaskForm.tsx` is a controlled-input form with: a required `title` text input, an optional `start_date` date input (HTML `<input type="date">`), an optional `time_window` select (`Anytime | Morning | Afternoon | Evening`), and a `device` select (`Any | Phone | Desktop`). On submit: build a `TaskCreate` payload (omit empty `start_date` as `null`, treat select "Anytime" as `time_window: null`, default `device` to `"any"`), call `api.createTask`, and on 200 reset all inputs to their defaults and trigger a parent re-fetch via a callback prop. On non-2xx, surface a human inline error message (no modal) and DO NOT reset the form. The form is rendered at the top of NowView so the empty state still has a useful next action.

6. **`<TaskRow />` renders a task with complete and delete affordances.** `frontend/src/components/TaskRow.tsx` accepts a `TaskResponse` plus callback props `onComplete: (id: number) => void`, `onDelete: (id: number) => void`, `onEdit: (id: number, payload: TaskUpdate) => void`. It renders the task title and (when defined) the context fields. A "complete" affordance (checkbox or button) calls `onComplete(task.id)` which the parent wires to `api.updateTask(id, {completed: true})`. A "delete" affordance asks for inline confirm (a second click within ~3s, or a small "confirm/cancel" inline UI — implementation choice; do NOT use `window.confirm()` because it blocks tests). After the user confirms, the parent calls `api.deleteTask(id)`. The task disappears from NowView on next re-fetch (it's no longer actionable because `completed === true` is filtered out), and the user does NOT navigate away (FR19).

7. **Inline edit on `<TaskRow />` updates fields.** When the user clicks an "edit" affordance, the row reveals editable controls for the same four fields as the create form (title, start_date, time_window, device). On save, the parent calls `api.updateTask(id, payload)` with **only the fields the user actually changed** (compare initial values against current values; build a `TaskUpdate` payload containing only the deltas). On success, the parent re-fetches; the row re-renders with the updated values. On non-2xx, the row stays in edit mode and surfaces an inline error.
    - **V1 limitation (documented):** the BE PATCH handler currently uses `payload.model_dump(exclude_none=True)`, which silently drops `null` values. The FE may send `{"start_date": null}` to clear a field, but the BE will not actually clear it. Frontend should disable "clear to none" UX in V1 — once a context field is set, the user can change it to another value but cannot un-set it back to null. To unset, the user can delete and recreate. (Closes a Story 1.4 deferred-work item by acknowledging the limitation explicitly in the FE; the BE patch is owned by a later story when settings/null-clear semantics are revisited.)

8. **No chip text literals in production FE code (NFR-A5).** `frontend/src/` (excluding `*.test.tsx`, `*.test.ts`) contains zero matches for chip-text literals: regexes `["'](morning|afternoon|evening)\s+only["']`, `["'](phone|desktop)\s+only["']`, `["']starts\s+(Mon|Tue|Wed|Thu|Fri|Sat|Sun)["']`. NowView does not render chips at all (chips are Epic 2's job in UpcomingView), but this AC enforces the seam early so future drift is caught. **A new Vitest architecture seam test** at `frontend/src/__tests__/architecture.test.ts` (or `frontend/src/test_architecture.test.ts`) runs the grep check programmatically and fails the test suite on any match. The test mirrors the BE's `test_architecture.py::test_nfr_a5_no_chip_text_outside_chips` pattern.

9. **Strict TypeScript + lint clean.** Add `"strict": true` to `frontend/tsconfig.app.json` if not already present (verify what TS 6.0 defaults are — Story 1.1 spec required strict, but the current `tsconfig.app.json` does not set it explicitly). All new source files compile under strict TypeScript with no `any`, no `@ts-ignore`, no `@ts-expect-error` (any of these in production code is a finding). `npm run lint` exits 0; `npm run build` (which runs `tsc -b && vite build`) exits 0.

10. **Vitest suite covers components, view, and architecture seam.** Tests live co-located next to the file under test (`*.test.tsx` for components/views, `*.test.ts` for `context.ts` and `api.ts`). Coverage:
    - `api.ts.test.ts`: each typed function builds the right URL and method, parses snake_case responses correctly, and throws on non-2xx (mock `fetch` via `vi.spyOn(globalThis, 'fetch')`).
    - `context.ts.test.ts`: `computeNow()` produces an ISO 8601 string with `T` separator and seconds, no `Z`, no offset; `computeDevice()` returns `'phone'` for a UA matching iPhone/Android *and* viewport <768, `'desktop'` otherwise. Mock `navigator.userAgent` and `window.innerWidth`.
    - `TaskForm.test.tsx`: renders all four inputs; submitting with required fields calls `onSubmit` (or whatever the create callback is) with the correct `TaskCreate` payload; resets after success; preserves input on error.
    - `TaskRow.test.tsx`: complete affordance calls `onComplete(id)`; delete affordance requires confirmation before calling `onDelete(id)`; edit reveals controls and save calls `onEdit(id, deltaPayload)` with only changed fields.
    - `NowView.test.tsx`: mounts, calls `fetchTasks` with `now`/`device` from `context`, renders honest empty state when no actionable tasks, renders only `is_actionable && !completed` tasks, re-fetches after a mutation. Mock `api.ts` via `vi.mock('../api')`.
    - `architecture.test.ts`: NFR-A5 grep test, asserts zero forbidden chip-text literals across `frontend/src/` excluding test files.
    - All tests pass under `npm test` (or `vitest run`).

11. **Vite scaffolding is fully removed.** All Story 1.1 demo content is deleted: `frontend/src/App.tsx` no longer contains the Vite/React logo demo or the count-button; `frontend/src/App.css` is removed (or emptied — implementation choice, but no demo styles); `frontend/src/index.css` is replaced with the bare reset (or removed in favour of `frontend/src/styles/global.css`); `frontend/src/assets/{hero.png,react.svg,vite.svg}` are deleted; `frontend/public/icons.svg` is deleted (it's only referenced by demo content); `frontend/README.md` either deleted or rewritten with a one-line project description (no verbatim Vite template). External anchors with `target="_blank"` are gone (closes a Story 1.1 deferred-work item — `rel="noopener noreferrer"` issue resolves itself when the demo anchors are deleted).

12. **End-to-end smoke against `docker compose`-style local stack.** With BE running (`uv run uvicorn todomad.main:app --port 8000` with CORS allowing `http://localhost:5173`) and FE dev server running (`npm run dev`), open `http://localhost:5173/`:
    - The page loads, no console errors, no 404s on assets.
    - The empty state is visible.
    - Submit a new task via the form; on success the task appears in the Now view (if its predicate is true given the current `now` and `device`) or the empty state is preserved (if the task is not actionable). Either is correct — log which behaviour you saw.
    - Submit a task that you expect to be non-actionable (e.g., `time_window: 'morning'` after noon). Confirm the Now view does NOT show it.
    - Click complete on an actionable task; it disappears.
    - Click delete; it disappears.
    - Edit; the change persists across a page reload.
    - All actions show the task list re-fetching (no stale data).

## Tasks / Subtasks

- [ ] **Task 1: Clean up Vite scaffolding** (AC: 11)
  - [ ] Delete `frontend/src/assets/hero.png`, `frontend/src/assets/react.svg`, `frontend/src/assets/vite.svg`. The `assets/` directory can stay; future stories may need it.
  - [ ] Delete `frontend/public/icons.svg` (only referenced by demo `<svg><use href="/icons.svg#...">` calls).
  - [ ] Delete `frontend/src/App.css` and `frontend/src/index.css` (demo styles). The bare `<button>` reset and any global rules will live in `frontend/src/styles/global.css` going forward.
  - [ ] Delete or rewrite `frontend/README.md` (it's the verbatim Vite template). One-line project description is fine: `# todomad — predicate-driven todo list (frontend)`.
  - [ ] Replace `frontend/src/App.tsx` with the routed shell (covered by Task 4).
  - [ ] Update `frontend/src/main.tsx` to import `./styles/global.css` instead of `./index.css`, and to wrap the app with `<BrowserRouter>` and `<ErrorBoundary>` (covered by Task 4).

- [ ] **Task 2: Verify and enable TypeScript strict mode** (AC: 9)
  - [ ] Read `frontend/tsconfig.app.json`. If `"strict": true` is not set under `compilerOptions`, add it. The existing options (`noUnusedLocals`, `noUnusedParameters`, `noFallthroughCasesInSwitch`) are useful but not equivalent to `strict`.
  - [ ] Run `cd frontend && npx tsc --noEmit -b` and confirm clean before moving on. (At this point, only the demo app exists and it should compile under strict — but if it doesn't, fix the demo enough to compile, since Task 1+4 will replace it anyway.)

- [ ] **Task 3: Write `frontend/src/api.ts`** (AC: 1, 9)
  - [ ] Define types matching the BE wire contract (see Dev Notes "API contract" section for exact shapes). Use `import type {}` for all type-only imports — `verbatimModuleSyntax: true` is enabled, so this is mandatory or the build fails.
  - [ ] Define `BASE_URL = '/api'` (relative; in dev, Vite proxies; in prod under Story 1.6's Docker, FE/BE share origin).
  - [ ] Define typed payload types: `TaskCreate`, `TaskUpdate` (all fields optional). Match the BE Pydantic shapes exactly.
  - [ ] Define typed response types: `Task`, `TaskResponse extends Task` with annotation fields.
  - [ ] Implement `fetchTasks`, `createTask`, `updateTask`, `deleteTask`. Each builds the URL, sets `Content-Type: application/json` for write methods, JSON-encodes the body, and `await fetch(...)`. After fetch: if `!response.ok`, `throw new ApiError(response.status, await response.text())` (or just `throw new Error(...)` if you don't need a custom class — but a typed error class makes inline error rendering cleaner). For DELETE, return `void` after status check.
  - [ ] Notice the `now` query param: when calling `fetchTasks`, build the URL with `URLSearchParams`. The BE rejects bare-date `now` strings (Story 1.4 review patch), so `computeNow()` MUST return a full datetime with `T` and seconds. (See Dev Notes "API quirks".)

- [ ] **Task 4: Write `frontend/src/context.ts`** (AC: 2, 9, 10)
  - [ ] `computeNow()` builds an ISO 8601 wall-clock string. Use `new Date()` for current local time; format manually with `getFullYear()`, `getMonth()+1`, `getDate()`, `getHours()`, `getMinutes()`, `getSeconds()` and zero-pad. **Do NOT use `Date.toISOString()`** — that returns UTC with `Z` suffix, which the BE 422s. Format: `YYYY-MM-DDTHH:mm:ss`. The seconds component matters: the BE's `_BARE_DATE` regex requires more than just `YYYY-MM-DD`.
  - [ ] `computeDevice()` returns `'phone'` if either: (a) `navigator.userAgent` matches `/iPhone|Android|iPad|iPod|Mobile/i`, OR (b) `window.innerWidth < 768`. Otherwise returns `'desktop'`. (The two-signal heuristic is intentional per FR29; either signal alone misses common cases.)
  - [ ] Export both as named exports. Both functions are pure and synchronous — no caching, no memoization. Each call re-evaluates against `Date.now()` and `navigator`.

- [ ] **Task 5: Write `frontend/src/components/ErrorBoundary.tsx`** (AC: 3)
  - [ ] React 19 still requires class components for error boundaries (no hook equivalent). Implement as a simple class with `state: { hasError: boolean }`, `static getDerivedStateFromError(error): State`, `componentDidCatch(error, info)` (log to console), and a render that returns `<div role="alert">Something went wrong. Refresh the page.</div>` when `hasError`, else `this.props.children`.
  - [ ] Co-locate `ErrorBoundary.test.tsx` with one test: child throws, boundary renders the fallback message; child is fine, boundary renders children unchanged.

- [ ] **Task 6: Write `frontend/src/App.tsx` and update `frontend/src/main.tsx`** (AC: 3)
  - [ ] `App.tsx`: defines `<Routes>` with one route — `<Route path="/" element={<NowView />} />`. Layout shell is minimal (a `<main>` wrapping the routed element). Import `NowView` lazily? **Don't bother** — V1 has 1 view in this story and 2 by 2.1; lazy-loading saves nothing.
  - [ ] `main.tsx`: import `BrowserRouter` from `react-router`, wrap `<ErrorBoundary><BrowserRouter><App /></BrowserRouter></ErrorBoundary>`. Keep `<StrictMode>` outermost (helpful for catching double-fire side effects in dev). Import `./styles/global.css` instead of `./index.css`.

- [ ] **Task 7: Write `frontend/src/components/TaskForm.tsx`** (AC: 5, 9, 10)
  - [ ] Function component with controlled inputs and local state for each of `title, startDate, timeWindow, device`. Default values: `title=''`, `startDate=''` (empty string; converted to `null` on submit), `timeWindow=''` (`'Anytime'` UI label, `null` payload), `device='any'`.
  - [ ] Props: `onCreated: (task: Task) => void` (parent re-fetches in response).
  - [ ] On submit: prevent default, build `TaskCreate` payload (`title` required, `start_date: startDate || null`, `time_window: timeWindow || null`, `device`), call `api.createTask`. On success, reset state to defaults and call `onCreated(result)`. On error, set local `error` state and render a `<div role="alert">{error}</div>` near the form.
  - [ ] Render: a `<form>` with `onSubmit`, four inputs/selects, and a submit button labeled "Add task". Use semantic HTML (`<label>` associated with each input — NFR-X1).
  - [ ] No CSS classes from the demo. Style minimally inline or via `global.css` — UX polish is not 1.5's primary concern, but it must be usable.

- [ ] **Task 8: Write `frontend/src/components/TaskRow.tsx`** (AC: 6, 7, 9, 10)
  - [ ] Function component with props `task: TaskResponse`, `onComplete: (id: number) => void`, `onDelete: (id: number) => void`, `onEdit: (id: number, delta: TaskUpdate) => void`.
  - [ ] Local state: `editing: boolean` (default false), `confirmingDelete: boolean` with auto-reset after 3 seconds via `setTimeout`. Use `useState` and `useEffect` (cleanup function clears the timer on unmount).
  - [ ] Render in non-edit mode: title + visible context fields (skip nulls and `device === "any"`) + "Complete" button + "Edit" button + "Delete" button.
  - [ ] Delete affordance: first click sets `confirmingDelete=true`; second click within 3s calls `onDelete(task.id)`. Display "Confirm?" or similar near the button while `confirmingDelete` is true.
  - [ ] Edit mode: render the same controls as TaskForm but pre-populated. On save, compare local state against `task` and build a `TaskUpdate` containing only the deltas. Call `onEdit(task.id, delta)`. Cancel reverts local state to the original.
  - [ ] Do NOT use `window.confirm()` — it blocks the test runner. Inline confirm is the pattern.
  - [ ] Do NOT render any chip text — chips are Epic 2's job. Skip the `reason_chip` field even though it's in `TaskResponse`.

- [ ] **Task 9: Write `frontend/src/views/NowView.tsx`** (AC: 4, 9, 10)
  - [ ] Function component with no props. Use `useState<TaskResponse[]>([])`, `useState<'loading' | 'ready' | 'error'>('loading')`, optional `useState<string>('')` for error text.
  - [ ] On mount and on every mutation, call `fetchTasks(computeNow(), computeDevice())`. The mutation handlers wired to `<TaskForm onCreated>`, `<TaskRow onComplete>`, `<TaskRow onDelete>`, `<TaskRow onEdit>` each: (1) call the API, (2) on success, re-fetch; (3) on error, set status to 'error' with the message.
  - [ ] Use `useEffect` for the initial fetch. Cleanup: a flag + check before `setState` to avoid setting state after unmount (React 19 dev mode double-mounts; this matters). Pattern:
    ```tsx
    useEffect(() => {
      let cancelled = false;
      api.fetchTasks(computeNow(), computeDevice())
        .then(tasks => { if (!cancelled) { setTasks(tasks); setStatus('ready'); } })
        .catch(err => { if (!cancelled) { setStatus('error'); setError(String(err)); } });
      return () => { cancelled = true; };
    }, []);
    ```
  - [ ] Filter for render: `tasks.filter(t => t.is_actionable && !t.completed)`. Important: include the `!t.completed` guard. Story 1.3's predicate intentionally does NOT factor `completed` into `is_actionable` — that was a deliberate split. The view is the right place to combine them.
  - [ ] Honest empty state: when filtered list is empty AND status is 'ready', render `<p>Nothing actionable right now.</p>`. Do NOT render all tasks as a fallback (FR18).
  - [ ] State updates immutable: `setTasks([...tasks, newTask])` and equivalents. Never mutate.

- [ ] **Task 10: Wire Vitest config and `setup.ts`** (AC: 10)
  - [ ] Add a `test` field to `frontend/vite.config.ts` (or create `frontend/vitest.config.ts`). Required keys:
    ```ts
    test: {
      environment: 'jsdom',
      globals: true,
      setupFiles: ['./src/setup.ts'],
    }
    ```
  - [ ] Create `frontend/src/setup.ts`: `import '@testing-library/jest-dom';`. This wires custom matchers like `toBeInTheDocument`.
  - [ ] Add a `"test": "vitest run"` script to `frontend/package.json` (currently has `dev`, `build`, `lint`, `preview` — no test script).
  - [ ] Confirm `npm test` runs cleanly with zero tests before authoring component tests (smoke check).

- [ ] **Task 11: Write component & view tests** (AC: 10)
  - [ ] `frontend/src/api.test.ts` — covers all four functions, mock fetch, assert URL/method/body shape and error throw on non-2xx.
  - [ ] `frontend/src/context.test.ts` — `computeNow()` format check, `computeDevice()` UA + viewport matrix.
  - [ ] `frontend/src/components/TaskForm.test.tsx` — render, submit, reset, error path.
  - [ ] `frontend/src/components/TaskRow.test.tsx` — complete callback, delete-with-confirm, edit-with-deltas.
  - [ ] `frontend/src/components/ErrorBoundary.test.tsx` — child throws, fallback renders.
  - [ ] `frontend/src/views/NowView.test.tsx` — mount + fetch, loading state, honest empty state, filter logic, re-fetch on mutation.

- [ ] **Task 12: Architecture seam test (NFR-A5 FE-side)** (AC: 8, 10)
  - [ ] Create `frontend/src/architecture.test.ts` (top-level under `src/`, NOT under `__tests__/` — Vitest auto-discovers `.test.ts(x)` anywhere under the project; convention here is co-located).
  - [ ] Import `readFileSync` and `globSync` from `node:fs` / `node:fs/promises` (or use `fast-glob` which is already a vitest peer). Glob `frontend/src/**/*.{ts,tsx}` excluding `*.test.ts(x)` and `setup.ts`.
  - [ ] For each file, scan for the three forbidden regexes:
    ```
    /["'](morning|afternoon|evening)\s+only["']/
    /["'](phone|desktop)\s+only["']/
    /["']starts\s+(Mon|Tue|Wed|Thu|Fri|Sat|Sun)["']/
    ```
  - [ ] Assert zero matches with a clear failure message listing offenders.
  - [ ] Test name and structure mirror the BE pattern (`test_nfr_a5_no_chip_text_outside_chips`).

- [ ] **Task 13: Configure Vite dev proxy + run E2E smoke** (AC: 12)
  - [ ] Add a dev proxy to `frontend/vite.config.ts`:
    ```ts
    server: {
      proxy: {
        '/api': 'http://localhost:8000',
      },
    },
    ```
    This way the FE dev server forwards `/api/*` to the running BE without CORS gymnastics. (Production mode under Story 1.6 will share origin.)
  - [ ] Start BE: `cd backend && uv run uvicorn todomad.main:app --reload --port 8000`.
  - [ ] Start FE: `cd frontend && npm run dev` (port 5173).
  - [ ] Walk through AC12's test plan in a browser. Capture a screenshot or note observed behaviour for each step in the Dev Agent Record's debug log.
  - [ ] If you see a CORS error, confirm `TODOMAD_CORS_ORIGINS` env (`backend/.env` if present) includes `http://localhost:5173`. Default is `http://localhost:5173` per `config.py`, so this should "just work".

- [ ] **Task 14: Final verification** (AC: 9, 10, 11, 12)
  - [ ] `cd frontend && npm test` → all green.
  - [ ] `cd frontend && npm run lint` → exit 0.
  - [ ] `cd frontend && npm run build` → exit 0 (this also verifies strict TypeScript).
  - [ ] BE side regressions: `cd backend && uv run pytest -q && uv run ruff check . && uv run ruff format --check .` — should still be 92/92 green from Story 1.4. Story 1.5 should NOT modify any backend code; if you do, you've drifted from scope.
  - [ ] Confirm `frontend/src/App.css`, `frontend/src/index.css`, `frontend/src/assets/{hero.png,react.svg,vite.svg}`, `frontend/public/icons.svg` are gone from `git status`.

## Dev Notes

### What this story is — and isn't

This is the moment todomad becomes a product. Stories 1.1–1.4 built the foundation (project init, schema, predicate, API). Story 1.5 wires it to a screen the user can actually see. The acceptance ceiling is Journey 1 from the PRD: capture a Tuesday's tasks, look at the calm Now view, feel the empty state as honest. If the empty state doesn't *land* — feel right, feel earned, not feel buggy — the product hasn't shipped.

This story does NOT implement:
- Upcoming view, reason chips, day grouping, infinite scroll → Epic 2
- Demo controls / time-and-device override panel → Epic 3
- Settings persistence, custom labels, JSON export → Epic 4
- Docker / containerization → Story 1.6

If you find yourself reaching for any of those, stop. They each have a story.

### API contract — exact shape the FE consumes

The FE talks to four endpoints, all under `/api`:

```
GET    /api/tasks?now=YYYY-MM-DDTHH:mm:ss&device=phone|desktop  →  TaskResponse[]
POST   /api/tasks                                                →  Task
PATCH  /api/tasks/{id}                                           →  Task
DELETE /api/tasks/{id}                                           →  204 (no body)
```

**TaskResponse (GET only):**
```ts
type TaskResponse = {
  id: number;
  user_id: number;
  title: string;
  start_date: string | null;     // 'YYYY-MM-DD'
  time_window: 'morning' | 'afternoon' | 'evening' | null;
  device: 'phone' | 'desktop' | 'any';
  completed: boolean;
  created_at: string;            // 'YYYY-MM-DD HH:MM:SS' (SQLite default — note the space, not T)
  updated_at: string;
  is_actionable: boolean;        // BE-computed via predicate
  reason_chip: string | null;    // BE-computed; null when actionable
};
```

**Task (POST/PATCH return):** same shape minus `is_actionable` and `reason_chip`.

**TaskCreate (POST body):**
```ts
type TaskCreate = {
  title: string;                                                 // required, 1–500 chars after strip
  start_date?: string | null;                                    // 'YYYY-MM-DD' or null
  time_window?: 'morning' | 'afternoon' | 'evening' | null;
  device?: 'phone' | 'desktop' | 'any';                          // default 'any'
};
```

**TaskUpdate (PATCH body):** every field optional; at least one must be provided (BE 422s empty body):
```ts
type TaskUpdate = {
  title?: string;                  // same validation as TaskCreate.title
  start_date?: string | null;      // 'YYYY-MM-DD' or null (NOTE: null currently silently dropped — see V1 limitation)
  time_window?: 'morning' | 'afternoon' | 'evening' | null;
  device?: 'phone' | 'desktop' | 'any';
  completed?: boolean;
};
```

**snake_case throughout.** TypeScript types use the same casing as the wire format — no auto-conversion. The frontend stays snake_case end to end. Don't introduce `camelcase-keys` or any conversion middleware.

### API quirks the dev agent will hit

These are real behaviours of the Story 1.4 API; understanding them prevents wrong-cause debugging.

1. **`now` MUST be a full datetime, not a bare date.** `?now=2026-04-29` is rejected with 422. `?now=2026-04-29T14:00:00` works. The BE has a regex (`_BARE_DATE`) that explicitly catches this. **Implication:** `computeNow()` must NOT return `Date.toISOString().slice(0,10)` or any similar truncation.

2. **`now` MUST NOT have a `Z` suffix or offset.** `?now=2026-04-29T14:00:00Z` is rejected with 422. `Date.toISOString()` always emits `Z` — DO NOT USE IT. Build the string manually with zero-padded local components.

3. **`device=any` is rejected at the request boundary.** It's only valid for the *task* attribute (a task can target "any" device). The *request* device is always concrete: `phone` or `desktop`. The TypeScript type for the query param is `'phone' | 'desktop'` — no `'any'`.

4. **POST with empty/whitespace `title` is 422'd.** Min 1 char after strip. Max 500. Whitespace-only and zero-width-only titles are also rejected (Story 1.4 review). The FE form should disable the submit button when the trimmed title is empty, AND surface the BE's 422 message if a slip-through happens.

5. **PATCH with empty body is 422'd.** Don't call `updateTask(id, {})`. The "deltas only" pattern (Task 8) naturally avoids this.

6. **PATCH null-clear silently drops.** Sending `{"start_date": null}` does NOT clear `start_date`; the BE's `model_dump(exclude_none=True)` filters it out. AC7 of this story acknowledges and documents this V1 limitation. The FE inline editor should not even expose a "clear to none" affordance for context fields. To unset, the user can delete and recreate.

7. **`task_id` in URL must be `1 ≤ id ≤ 2^63-1`.** Negative or zero or huge → 422. Trust the int-from-DB pipeline; this only matters if you accept a hand-typed id from somewhere (don't).

8. **DELETE on a missing id returns 204, not 404.** Idempotent contract from Story 1.2. Don't surface "task already gone" as a UX error.

9. **The default port pairing in dev:** BE on 8000, FE on 5173. CORS allow-list is `http://localhost:5173` by default in `backend/src/todomad/config.py`. The Vite dev proxy (Task 13) sidesteps CORS entirely by making `/api/*` requests same-origin from the FE's perspective.

### `computeNow()` — the right way to format

```ts
export function computeNow(): string {
  const d = new Date();
  const pad = (n: number) => String(n).padStart(2, '0');
  return (
    `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}` +
    `T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
  );
}
```

`d.getMonth()` is 0-indexed — the `+1` is essential. Do NOT use `Intl.DateTimeFormat` or any library; one stdlib call and a pad helper is enough.

### `computeDevice()` — UA + viewport rule

Per FR29:

```ts
export function computeDevice(): 'phone' | 'desktop' {
  const ua = navigator.userAgent;
  const isMobileUA = /iPhone|Android|iPad|iPod|Mobile/i.test(ua);
  const isNarrow = window.innerWidth < 768;
  return isMobileUA || isNarrow ? 'phone' : 'desktop';
}
```

Edge cases the test should cover: an iPhone UA on a wide window (returns `'phone'` via UA branch), a desktop UA on a narrow window — say 600px (returns `'phone'` via viewport branch — phones come in many viewport sizes; resizing a desktop browser to a narrow column shouldn't classify as desktop because the layout would behave like a phone), a desktop UA on a wide window (returns `'desktop'`).

### Re-fetch model — page-load refresh, not a cache

Per FR20, NowView re-fetches on mount and after every mutation. There is NO client-side cache, NO stale-while-revalidate, NO optimistic updates. The pattern is:

1. Component mount → fetch.
2. User action (create/complete/delete/edit) → API call → on success, re-fetch the full list.
3. State is whatever the last response said.

This is intentional. It keeps `is_actionable` correct (the predicate runs server-side, the result is shipped on each fetch). Optimistic updates would require recomputing the predicate client-side, duplicating logic the architecture deliberately puts in `domain/predicate.py` (NFR-A2).

If you find yourself wanting `useSWR` or `react-query` or `TanStack Query`, stop — Architecture says React built-ins only.

### Why a class-based ErrorBoundary in 2026

React 19 still requires class components for error boundaries. There is no hook equivalent (`useErrorBoundary` is not in core; `react-error-boundary` is a community package — don't add it for V1). The class is ~20 lines; write it once and never touch it again.

### Tests live next to the file under test

Vitest auto-discovers `*.test.{ts,tsx}` anywhere under the project. Co-locate per Architecture line 711:
- `frontend/src/components/TaskRow.tsx` → `frontend/src/components/TaskRow.test.tsx`
- `frontend/src/views/NowView.tsx` → `frontend/src/views/NowView.test.tsx`
- etc.

The single exception is the architecture seam test (`frontend/src/architecture.test.ts`) which is project-wide and lives at the `src/` root.

### Mocking patterns for Vitest

- **Mock `fetch`:** `vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({...}), { status: 200, headers: {'Content-Type': 'application/json'} }))`.
- **Mock `api.ts` from a view test:** `vi.mock('../api', () => ({ fetchTasks: vi.fn(...), ... }))` at module top.
- **Mock `navigator.userAgent`:** `vi.stubGlobal('navigator', { userAgent: 'Mozilla/5.0 ... iPhone ...' })`. Restore in `afterEach` with `vi.unstubAllGlobals()`.
- **Mock `window.innerWidth`:** `vi.stubGlobal('window', { innerWidth: 500 })` — but be careful, this replaces the entire `window` object. Better: `Object.defineProperty(window, 'innerWidth', { value: 500, configurable: true })`.

### File & directory layout

**New files:**
- `frontend/src/api.ts` (replaces stub)
- `frontend/src/context.ts` (replaces stub)
- `frontend/src/App.tsx` (replaces demo content)
- `frontend/src/components/ErrorBoundary.tsx`
- `frontend/src/components/TaskForm.tsx`
- `frontend/src/components/TaskRow.tsx`
- `frontend/src/views/NowView.tsx`
- `frontend/src/styles/global.css` (was an empty placeholder; populate with minimal usable styling)
- `frontend/src/setup.ts` (Vitest test setup)
- `frontend/src/architecture.test.ts` (NFR-A5 grep)
- `frontend/src/api.test.ts`
- `frontend/src/context.test.ts`
- `frontend/src/components/{ErrorBoundary,TaskForm,TaskRow}.test.tsx`
- `frontend/src/views/NowView.test.tsx`

**Modified files:**
- `frontend/src/main.tsx` (BrowserRouter + ErrorBoundary wrapping)
- `frontend/vite.config.ts` (add `test` field for Vitest, add `server.proxy` for `/api`)
- `frontend/tsconfig.app.json` (add `"strict": true` if missing)
- `frontend/package.json` (add `"test": "vitest run"` script)
- `frontend/README.md` (rewrite to one line, or delete)

**Deleted files:**
- `frontend/src/App.css`
- `frontend/src/index.css`
- `frontend/src/assets/hero.png`
- `frontend/src/assets/react.svg`
- `frontend/src/assets/vite.svg`
- `frontend/public/icons.svg`

**No changes to:**
- `backend/**` — Story 1.5 is FE-only. If you find a BE bug, document it in `deferred-work.md` and keep it deferred.
- `frontend/src/assets/` directory (keep the directory, just delete the demo files inside it)
- `frontend/public/favicon.svg` (keep — browsers expect it)
- `frontend/eslint.config.js` (existing flat config is fine)

### Anti-patterns the dev agent will be tempted by — DON'T

- **Don't use `Date.toISOString()` for `now`.** Returns UTC with `Z`; BE 422s.
- **Don't use `Date.now()` to format.** Returns a number of milliseconds since epoch; you need a `Date` object for the local-component getters.
- **Don't truncate `now` to a date.** `now.split('T')[0]` looks innocent but the BE rejects bare-date.
- **Don't add a state-management library.** No Redux, Zustand, Jotai, Recoil, TanStack Query, useSWR. Architecture pinned React built-ins.
- **Don't add a CSS framework.** No Tailwind, Bootstrap, Material UI, Chakra. Vanilla CSS in `global.css`.
- **Don't use `window.confirm()` for delete.** It blocks the test runner. Inline confirm is the pattern.
- **Don't filter `is_actionable` server-side.** The list endpoint ships ALL tasks with annotation; FE filters. Story 1.4 ships that contract; reusing it across Now and Upcoming views is the whole point.
- **Don't add `is_actionable && !completed` to the predicate.** Story 1.3 explicitly kept `completed` out of `is_actionable`. The view combines them — stay on this side of that line.
- **Don't render `reason_chip` in NowView.** Chips are Epic 2's job. The architecture seam test will fail if you render any chip text.
- **Don't add `rel="noopener noreferrer"` to anchors that no longer exist.** The Vite demo's `target="_blank"` anchors get deleted in Task 1 — the deferred-work entry resolves itself.
- **Don't use `any` or `@ts-ignore`/`@ts-expect-error` in production code.** Strict TS plus typing-discipline keeps the wire contract honest. If you really cannot type something, escalate; don't ratchet down strictness.
- **Don't use `import sqlite3` or any SQL strings in the FE** (obviously). The NFR-A1 grep test only scans the BE, but the spirit applies — the FE never talks to the DB except via `/api/*`.
- **Don't expose a "clear context field to null" UX in V1.** PATCH null-clear is a deferred V1 limitation. The form should not have a "Clear" button on the existing context fields. Once a context field is set, the user can change it but not unset it. (Documented limitation; not a polish bug for 1.5 to fix.)
- **Don't use `with TestClient(app)` patterns** — those are BE-only Python idioms.
- **Don't mock `api.ts` in the `api.test.ts` itself.** Mock `fetch`, not the module under test.
- **Don't write `console.log` in production code.** `console.error` for the ErrorBoundary's `componentDidCatch` is fine; nothing else.
- **Don't import from `react-router-dom`.** That package was deprecated in v7; the import is now just `react-router`. Check `package.json`: it's `"react-router": "^7.14.2"`, no `-dom`.
- **Don't add `eslint-plugin-jsx-a11y` for accessibility lint** — V1 spec says no formal a11y tier (NFR-X3). Semantic HTML hygiene only.

### Testing standards

- Vitest auto-discovers `*.test.{ts,tsx}` under `frontend/src/`
- Run from `frontend/` cwd: `npm test` (= `vitest run`)
- jsdom environment configured in `vite.config.ts → test.environment`
- `@testing-library/jest-dom` matchers via `setup.ts` (`import '@testing-library/jest-dom'`)
- For component tests: prefer `render(<Component {...props} />)`, query via `screen.getByRole/getByLabelText/getByText`, interact via `fireEvent` or `userEvent` (already a dep)
- For API tests: mock `globalThis.fetch` with `vi.spyOn`, assert URL, method, body, headers, and response handling
- For view tests: mock `../api` via `vi.mock` (hoisted), inject the data the view should render
- For the architecture seam test: use Node's `node:fs` (`readFileSync`, `globSync` or `readdirSync` recursively) — don't add a glob library dependency just for one test

### Latest tech information

- **React 19.2.5** (in `package.json`): hooks API as ever. New in 19: stable `<Suspense>` for data, `use()` hook for promises, `<form>` action prop. Story 1.5 doesn't need any of these — plain controlled inputs and `useEffect` are fine.
- **react-router 7.14.2** (in `package.json`): the package was renamed from `react-router-dom` to just `react-router` in v7. Imports: `import { BrowserRouter, Routes, Route } from 'react-router'`. Declarative mode is used (matches Architecture's pattern).
- **Vite 8.0.10** (in `package.json`): config shape unchanged from 6. The `server.proxy` for dev is a single-line addition.
- **Vitest 4.1.5** (in `package.json`): Vitest 3+ requires `globals: true` in config OR explicit `import { describe, it, expect, vi } from 'vitest'`. Pick one and be consistent — Architecture didn't specify.
- **TypeScript 6.0.2** (in `package.json`, `~6.0.2`): `verbatimModuleSyntax: true` is already set in `tsconfig.app.json` — this means types must be imported with `import type`, otherwise the build emits broken JS. `erasableSyntaxOnly: true` is also set — bans non-erasable runtime syntax (parameter properties, `enum`, namespaces with values). Use `const` objects + `as const` instead of enums; use plain class fields instead of TS-only parameter properties.
- **@testing-library/react 16.3.2** (in `package.json`): React 19 compatible. `render`, `screen`, `fireEvent` are the primary surface.

### Previous story intelligence

**From Story 1.4 (BE API):**
- API surface shape was finalized — see "API contract" section above. Don't deviate.
- Story 1.4's review pass closed three Story 1.3 deferreds (malformed `start_date`, `device="any"`, tz-aware `now`). The FE must respect all three contractually — see "API quirks".
- Two Story 1.4 deferred items remain. The PATCH null-clear limitation directly affects this story's UX (see V1 limitation note). The "predicate ValueError on legacy malformed rows" item is BE defense-in-depth; it doesn't affect the FE because all rows the FE sees are validated on insert.
- Story 1.4 confirmed the response wire format with a smoke test against `uvicorn`: e.g., a freshly-posted task came back with `"created_at":"2026-04-29 13:26:20"` (note: space separator, not `T`, because SQLite's `datetime('now')` defaults to space). The FE's `Task` type field for these timestamps should be `string` — don't try to parse to `Date` unless you have to (the dev needs to render them, and rendering raw is fine for V1).
- Story 1.4 used `status.HTTP_422_UNPROCESSABLE_CONTENT` (renamed from `_ENTITY` per RFC 9110). On the wire it's still `422`. FE should never need to read the status code distinction.

**From Story 1.3 (predicate + chips):**
- `is_actionable` is the AND of three context conditions, NOT including `completed`. The FE NowView does the `is_actionable && !completed` combination — Story 1.3 deliberately kept those axes separate.
- `compute_chip` returns `null` for actionable tasks. NowView ignores `reason_chip` entirely; UpcomingView (Epic 2) consumes it.

**From Story 1.1 (project init):**
- Vite scaffolding is still in place. Story 1.5 deletes it (Task 1). The deferred-work entry for "Vite scaffolding cleanup" closes when this story ships.
- `from __future__ import annotations` was rejected (BE only — irrelevant here).
- ESLint flat config is in place; no need to refactor it.
- TypeScript strict mode was *intended* per architecture but is NOT explicitly set in `tsconfig.app.json`. Task 2 closes this gap.

### Project structure notes

- The `frontend/src/views/` and `frontend/src/components/` directories exist but are empty. Story 1.5 fills them.
- `frontend/src/styles/global.css` is a one-line placeholder. Story 1.5 owns the real content.
- `frontend/src/api.ts` and `frontend/src/context.ts` are stubs with `export {};`. Story 1.5 implements both.
- `frontend/public/` has `favicon.svg` (keep) and `icons.svg` (delete in Task 1).
- No backend changes: do NOT modify any file under `backend/`. If a BE bug surfaces during the E2E smoke (Task 13), document it in `deferred-work.md` and ship the FE.

### References

- [Epics: Story 1.5 acceptance criteria](_bmad-output/planning-artifacts/epics.md) — the original Given/When/Then ACs (epics.md:467–537)
- [PRD: FR1–FR9 task CRUD, FR16–FR20 Now view, FR28–FR29 time/device context](_bmad-output/planning-artifacts/prd.md)
- [Architecture: Frontend Architecture](_bmad-output/planning-artifacts/architecture.md#frontend-architecture) (architecture.md:291–308)
- [Architecture: Format Patterns — JSON snake_case, datetime wall-clock, no envelope](_bmad-output/planning-artifacts/architecture.md#format-patterns) (architecture.md:469–497)
- [Architecture: Pattern Examples — JSON snake_case both directions](_bmad-output/planning-artifacts/architecture.md#pattern-examples) (architecture.md:632–646)
- [Architecture: Frontend project structure](_bmad-output/planning-artifacts/architecture.md#complete-project-directory-structure) (architecture.md:710–747)
- [Architecture: Communication patterns — re-fetch on mutation, immutable state updates](_bmad-output/planning-artifacts/architecture.md#communication-patterns) (architecture.md:498–520)
- [Architecture: Enforcement guidelines — NFR-A5 chip text seam (FE-side)](_bmad-output/planning-artifacts/architecture.md#enforcement-guidelines) (architecture.md:548–566)
- [Story 1.4 implementation](_bmad-output/implementation-artifacts/1-4-task-crud-api-and-list-endpoint-with-predicate-annotation.md) — exact API shapes, validation rules, deferred items
- [Story 1.3 implementation](_bmad-output/implementation-artifacts/1-3-predicate-and-chip-vocabulary-test-first.md) — `is_actionable` + `compute_chip` contracts (FE consumes their outputs verbatim)
- [Story 1.1 implementation](_bmad-output/implementation-artifacts/1-1-project-initialization-and-architecture-seam-tests.md) — Vite scaffolding decisions, deferred items 1.5 closes
- [Deferred work](_bmad-output/implementation-artifacts/deferred-work.md) — Vite cleanup (line 23), `noopener` anchors (line 24), PATCH null-clear (line 5)
- [React Router v7 docs](https://reactrouter.com/) — declarative mode, `BrowserRouter`, `Routes`, `Route` (note: `react-router`, not `react-router-dom`)
- [Vitest config](https://vitest.dev/config/) — `test` field shape, `setupFiles`, `environment: 'jsdom'`
- [Testing Library — best practices](https://testing-library.com/docs/queries/about/) — query priority, `getByRole` over `getByTestId`

## Dev Agent Record

### Agent Model Used

claude-opus-4-7[1m]

### Debug Log References

### Completion Notes List

### File List
