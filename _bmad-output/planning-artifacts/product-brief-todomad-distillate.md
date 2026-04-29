---
title: "Product Brief Distillate: todomad"
type: llm-distillate
source: "product-brief-todomad.md"
created: "2026-04-29T08:06:00Z"
purpose: "Token-efficient context for downstream PRD creation"
---

# todomad — Detail Pack

Dense, themed overflow from product-brief discovery. Read alongside the executive brief — this is the "everything else worth knowing" companion.

## Project Context

- **First-time BMad run.** todomad is partly a real personal tool, partly a deliberately-small build to learn BMad end-to-end. Brief was written assuming the next stages (PRD, architecture, sprint, dev) will all run.
- **One-day timebox is firm.** ~8 working hours. Design every downstream artifact (PRD, sprint plan) to fit one day with built-in cut-list ranking, not to expand into a week.
- **Single-user product, single developer.** No team velocity assumptions, no stakeholder review cycles, no fundraising-shaped artifacts.

## Core Product Hypothesis

- **Suppression-by-default is the entire product.** If the Now view doesn't feel materially different from a plain todo list, todomad has failed even if every feature ships.
- **Predicate is the heart**: `is_actionable(task, now, device) -> bool`. Every condition is one clause of this predicate. Every future condition (calendar, energy, location) snaps into the same predicate without changing the rest of the app.
- **Trust mechanic is non-negotiable**: every hidden task must be visible in the Upcoming view *with an explicit reason chip* (`hidden until Mon`, `evening only`, `desktop only`). Suppression without explanation breaks trust and the whole product.
- **Stance: deterministic, not AI.** "The user is always the scheduler; the app is just the filter." This is a values statement, not just a tech choice. Future "smart" features must preserve explainability.

## V1 Scope (One Day, Ranked)

### Must (cannot ship without)
- Create / edit / complete / delete tasks
- Three context fields: `start_date` (date or null), `time_window` (single-select named window or null), `device` (`phone` | `desktop` | `any`)
- Now view (default) — predicate-filtered
- Upcoming view — Todoist-style infinite scroll, grouped by day, reason chips on every hidden row
- SQLite single file, JSON API, web FE
- Browser-local-time as clock source
- Hard-coded time-of-day windows: `morning 06:00–12:00`, `afternoon 12:00–18:00`, `evening 18:00–23:00`

### Should (ship if time allows)
- Custom device label override in settings
- Demo-time affordance — UI control to override "now" and current device for demoing
- JSON export of all tasks (one-click backup)

### Drop-if-tight (named fallback paths)
- Custom device label → ship auto-detect only
- Demo affordance → demo with already-passed start dates and dev-tool device toggle

## Explicit Anti-Features (rejected, not just deferred)

- **AI auto-scheduling** — rejected on principle. Motion/Reclaim/Sunsama fatigue is a marketing position; introducing AI placement contradicts the deterministic stance.
- **Notifications / reminders** — rejected for v1. The product is a passive surface, not a nag.
- **Team collaboration / sharing / comments** — rejected. Single-user product.
- **Energy levels, weather** — rejected for v1. Mentioned as "maybe later" but not committed; treat as speculative.

## Deferred (acknowledged v2+ priorities, ordered)

1. **Recurring tasks** — known tension with the daily-usability success criterion (real workflows lean heavily on recurring items: standup, email check, evening review). First v2 candidate.
2. **Auth + multi-user** — seams designed in v1 (`current_user()` function). Schema additions needed (user_id on tasks).
3. **Calendar busy/free integration** — read-only ICS feed; another suppression condition. Preserves no-AI stance.
4. **More conditions**: location, dependencies on other tasks, who's around.
5. **Additional frontends** (CLI, Raycast extension, native mobile, menu-bar widget) — possible because of the JSON API contract. "One engine, many surfaces."

## Architectural Seams Committed In V1

These exist in v1 specifically so post-v1 additions are not rewrites:

- **Repository layer** — all task queries through one module. SQLite → Postgres later = rewrite one file.
- **`current_user()` function** — returns singleton user today, returns authenticated user when auth lands. Every eventually-user-scoped query already calls it.
- **Predicate as a single named function** — `is_actionable(task, now, device) -> bool`. New conditions are new clauses of this function, never new app surface.
- **JSON API as the only FE↔BE contract** — no shared models, no server-rendered HTML coupling. Same engine can serve future frontends.
- **Browser-local-time** — server never asks "what time is it." Always receives `now` from client. Time-zone behavior trivially correct.
- **Device detection** — UA hint + viewport width threshold; settings override or manual selector when ambiguous.

## Predicate Semantics (Pinned Decisions)

- Three conditions combined with **logical AND**.
- **Unset field = "no constraint"** for that dimension. Task with no start date is always start-date-actionable; task with no window is always time-actionable; task with no device tag (or `any`) is always device-actionable.
- A task with **all three unset** is always visible.
- **Time-window edges**: inclusive start, exclusive end (standard half-open interval). At 12:00:00 sharp, `morning 06:00–12:00` task is no longer visible.
- **Refresh model**: page-load only. No live clock-tick re-render. If you load at 11:59:59 a morning task is visible; reload at 12:00:00 and it's gone.

## Acceptance Tests (Lift Into Sprint)

These came out of brief review; they should become dev-story acceptance criteria verbatim:

| Scenario | Now view? |
|----------|-----------|
| start = tomorrow, no other constraints, viewed today | hidden (start) |
| no start, window = morning, viewed at 14:00 | hidden (window) |
| no start, window = morning, viewed at 09:00 | visible |
| device = `desktop`, viewed in mobile browser | hidden (device) |
| no constraints set | visible |
| start = today, window = afternoon, device = `desktop`, at 14:00 on desktop | visible |
| start = today, window = afternoon, device = `desktop`, at 14:00 on phone | hidden (device) |

## Success Criteria (V1)

- **Demo-ability**: 60-second live demo. Add 3 tasks with different conditions, change simulated time/device, watch Now view change.
- **Daily usability**: builder uses todomad as primary list for **one week** (not two — two-week bar deferred until recurring tasks land). "Falls back" defined as logging any task elsewhere.
- **Architectural cleanliness**: adding auth, swapping SQLite, adding a frontend is a clearly bounded change touching the named seams above.

## Longer-Term Signals (Don't Build Yet, But Worth Watching)

- Time on Now view vs. Upcoming view — Now should dominate.
- Proportion of completed tasks actioned same-day they first appeared.
- Manual filter override rate — high rate = the model is wrong.

## Deployment Posture (V1)

- **Self-hosted only** — loopback or private network. "Anyone with the URL sees the tasks" is the explicit security posture for v1.
- **Not for public hosting** without adding at minimum a shared-secret token (not in v1 scope).
- **No backups by design** beyond optional JSON export. Single SQLite file, single source of truth, no sync.

## Competitive Intelligence Worth Preserving

Each entry shaped a specific brief decision:

- **OmniFocus** — has defer dates + tags + a Forecast/Available perspective. Closest spiritual ancestor. Apple-only, steep learning curve, calm-list view requires perspective configuration. *Why it matters:* validates that the suppression primitives have demand; differentiation hinges on default behavior, not novelty.
- **Things 3** — start dates quietly hold tasks out of Today. Apple-only, no time-of-day or device-aware filtering, tag filtering manual. *Why it matters:* even the cleanest defer-date implementation doesn't extend to time-of-day or device — the gap is real.
- **Todoist** — no real defer date; future-dated tasks still show in Today/Upcoming. Lack of defer is a known dealbreaker for GTD users (forum-documented migration trigger). *Why it matters:* the "Upcoming" view UX pattern that todomad borrows is from Todoist; the suppression behavior is the inverse of Todoist's design.
- **Amazing Marvin** — has explicit do-date / due-date / start (hide-until) / end-date. Hugely configurable, ADHD-friendly positioning. *Why it matters:* suppression is opt-in via "strategies" rather than the default — proves the wedge ("zero-config default") is unowned.
- **Motion / Reclaim / Sunsama** — AI auto-scheduling category. Calendar-centric, not context-aware. Motion specifically critiqued as "too opinionated, constantly needs correction." Expensive ($20–34/mo). *Why it matters:* todomad's deterministic stance is positioned directly against this category. The user fatigue is documented and recent.

## User Sentiment Signals (From Web Research)

- "List of shame" / overwhelm is the single most-cited todo-app pain.
- "Guilt-free / no-streak" demand is rising — users want missed tasks to roll over quietly.
- GTD users on forums repeatedly migrate Todoist → OmniFocus/Things specifically for hide-until behavior.
- "AI moved my task" is a documented frustration — opens space for explainable filtering.

## Open Questions (Punted to Architecture / PRD Stage)

- **Settings persistence** — same SQLite DB as tasks, or separate config file? (Affects schema and migration story.)
- **SQLite file location on disk** — project root? `~/.todomad/`? Configurable via env var? (Architect's call.)
- **JSON export format** — flat array of task records, or structured with metadata + version? (Forward-compat for future schema changes.)
- **Demo affordance UX** — separate "demo mode" toggle, dev-only URL parameter, or always-available "set fake now" control? (PRD-level decision.)
- **Reason chip wording** — exact text for each chip (`hidden until Mon` vs. `starts Mon` vs. `not yet`). Small but UX-loaded.

## Scope Signals (User-Stated, Verbatim Intent)

- "Just me for now" — single-user is the design center, not a constraint to shed later.
- "Web based, with a BE and a FE, we might want to add other FEs later" — multi-frontend is a real future concern, not hypothetical.
- "SQLite database for now, but we might want to change database later, so let's make that flexible" — explicit instruction; affects architecture.
- "No auth for right now, but we'll want to add it later, so let's make the code flexible" — explicit instruction; affects architecture seams (`current_user()`).
- "I want to get it done today" — hard timebox.
- "A good demo that shows the USP" — primary v1 success shape (demo-ability), not daily-driver perfection.
