---
stepsCompleted:
  - step-01-init
  - step-02-discovery
  - step-02b-vision
  - step-02c-executive-summary
  - step-03-success
  - step-04-journeys
  - step-05-domain-skipped
  - step-06-innovation-skipped
  - step-07-project-type
  - step-08-scoping
  - step-09-functional
  - step-10-nonfunctional
  - step-11-polish
  - step-12-complete
releaseMode: single-release
inputDocuments:
  - _bmad-output/planning-artifacts/product-brief-todomad-distillate.md
documentCounts:
  briefs: 1
  research: 0
  brainstorming: 0
  projectDocs: 0
workflowType: 'prd'
classification:
  projectType: web_app
  domain: general
  complexity: low
  projectContext: greenfield
  scopeModifiers:
    - self-hosted-single-user
    - api-first
  specificationComplexity: medium
---

# Product Requirements Document - todomad

**Author:** Al
**Date:** 2026-04-29

## Executive Summary

todomad is a single-user, self-hosted, deterministic-suppression todo app built around one predicate: `is_actionable(task, now, device) -> bool`. The default Now view shows only tasks that are actionable *right now, on this device*; everything else lives in Upcoming with an explicit reason chip explaining why it's hidden. The product is the inverse of mainstream todo apps: it filters before it lists, rather than listing everything and letting the user filter.

The user is a single developer (also the builder) who wants a calm, no-streaks, no-nag todo list that respects context — start dates, time-of-day windows, and device — without surrendering scheduling authority to an AI. The deeper problem isn't todo-list volume; it's misaligned visibility. Existing apps treat visibility as a UX problem (sort, filter, tag); todomad treats it as a predicate problem (compute actionability, hide the rest, explain every hide).

V1 is a one-day build (~8 working hours) targeting two success shapes: a 60-second live demo of suppression behaviour, and the builder using todomad as their primary list for one week without falling back to another tool.

### What Makes This Special

**Suppression-by-default is the entire product.** The Now view is not a configurable mode or a saved filter — it *is* the app. If Now doesn't feel materially different from a plain todo list, the product has failed even if every feature ships.

**Deterministic, not AI — and that's a values stance.** Positioned directly against Motion / Reclaim / Sunsama category fatigue. *"The user is always the scheduler; the app is just the filter."* Trust comes from explainability: every hidden task carries a reason chip (`hidden until Mon`, `evening only`, `desktop only`) visible in the Upcoming view. Suppression without explanation is a forbidden pattern.

**One predicate, infinite extensibility.** Every actionability condition — start date, time window, device today; calendar, location, energy later — is a clause of `is_actionable(task, now, device)`. New conditions extend the predicate, not the app surface. This is also why the architecture has named seams (repository layer, `current_user()`, JSON API contract): "one engine, many surfaces" is a real future direction, not hypothetical.

The differentiation moment: opening todomad at 2pm on a phone, seeing 3 tasks instead of 47, and trusting the empty space because each hidden task is visible-and-explained one tap away.

## Project Classification

- **Project Type:** Web application (browser FE + JSON API + SQLite BE)
- **Domain:** General productivity — no regulatory or compliance complexity
- **Domain Complexity:** Low
- **Specification Complexity:** Medium — predicate semantics (interval edges, "no constraint" defaults, page-load refresh model) are load-bearing and exhaustively specified
- **Project Context:** Greenfield
- **Scope Modifiers:**
  - *Self-hosted, single-user* — loopback or private network only; no SEO, no formal accessibility tier, no public-hosting concerns in V1
  - *API-first* — JSON API is the durable artifact; web FE is the reference (and only V1) consumer. Future frontends (CLI, Raycast, native mobile) are explicit V2+ direction

## Success Criteria

### User Success

The user is the builder. There are two crisp success moments:

- **The demo moment.** In a 60-second live demo, a viewer (no prior context) understands suppression-by-default without verbal explanation. The user adds 3 tasks with different context constraints, scrubs simulated time and device, and the Now view changes visibly. *"I get it"* should arrive within the first 30 seconds.
- **The trust moment.** The first time the user opens todomad, sees fewer tasks than they have in the database, and *doesn't* feel anxious about it — because the Upcoming view shows every hidden task with an explicit reason chip one tap away. Trust through explainability is the primary user experience win.

### Business Success

todomad has no commercial business model. It is (a) a personal productivity tool for a single developer, and (b) a deliberate end-to-end run of the BMad workflow as a learning exercise. The "business success" axis is therefore reframed as **process success**:

- BMad workflow (brief → PRD → architecture → sprint → dev) runs to completion within the timebox
- Lessons learned captured and applicable to subsequent BMad runs

### Technical Success

V1 ships with intact architectural seams: each of the following post-V1 changes must be a clearly bounded edit, not a refactor:

- **Adding auth** touches only `current_user()` and a schema migration adding `user_id`
- **Swapping SQLite for Postgres** touches only the repository layer module
- **Adding a CLI / Raycast frontend** touches no backend code (consumes the same JSON API)
- **Adding a new actionability condition** (e.g., calendar) is a new clause of `is_actionable()` plus a new schema field

If any of those changes would require touching code outside the named seam, the architecture has failed regardless of feature completeness. (Testable form of these criteria: see [NFR-A1 through NFR-A6](#architectural-cleanliness-technical-success-quality-attribute).)

### Measurable Outcomes

- **Demo deliverable on day 1.** A repeatable 60-second demo flow exists by end of build day.
- **Daily usability over 1 week.** Builder uses todomad as primary task list for 7 consecutive days. "Falls back" is defined as: logging any task in another tool (Apple Reminders, paper, Slack saves, etc.). 0 fallback days = success.
- **Acceptance scenarios pass.** All 7 acceptance scenarios in the brief (Now view visibility for varied predicate inputs) pass on shipped V1.
- **Trust mechanic intact.** Every Now-view-hidden task is visible in Upcoming with a reason chip. No "missing without explanation" states.

### Anti-Goals (Explicit Non-Success)

These are *not* success metrics, and explicitly should not be optimised for in V1:

- Number of users (single-user product)
- Engagement / session duration / DAU (a passive surface, not a nag — low engagement may be a *positive* signal)
- Feature count or "AI-ness" of the experience
- Public hosting readiness, SEO, multi-tenant safety

## Product Scope

### MVP — Minimum Viable Product (the "Must" list, fits one day)

- Create / edit / complete / delete tasks
- Three context fields per task: `start_date` (date or null), `time_window` (single-select named window or null), `device` (`phone` | `desktop` | `any`)
- Now view (default) — predicate-filtered
- Upcoming view — Todoist-style infinite scroll, grouped by day, **reason chip on every hidden row**
- SQLite single file, JSON API, web FE
- Browser-local-time as clock source
- Hard-coded time-of-day windows: `morning 06:00–12:00`, `afternoon 12:00–18:00`, `evening 18:00–23:00`

### Growth Features — Post-MVP (the "Should" list, ship if time allows)

- Custom device label override in settings *(fallback: ship UA-based auto-detect only)*
- Demo-time affordance — UI control to override "now" and current device for demoing *(fallback: demo with already-passed start dates and dev-tool device toggle)*
- JSON export of all tasks (one-click backup)

### Vision — Future (deferred V2+, ordered by intent)

1. **Recurring tasks** — known tension with daily-usability success criterion (standup, email check, evening review). First V2 candidate.
2. **Auth + multi-user** — V1 seams already designed (`current_user()`, schema additions only).
3. **Calendar busy/free integration** — read-only ICS feed, another suppression condition. Preserves no-AI stance.
4. **More conditions** — location, dependencies on other tasks, "who's around"
5. **Additional frontends** — CLI, Raycast extension, native mobile, menu-bar widget. Possible because of the JSON API contract.

### Explicit Anti-Features (Rejected, Not Deferred)

- **AI auto-scheduling** — rejected on principle, contradicts deterministic stance
- **Notifications / reminders** — V1 is a passive surface, not a nag
- **Team collaboration / sharing / comments** — single-user product
- **Energy levels, weather** — speculative, not committed

## User Journeys

### Note on Journey Coverage

V1 is single-user, self-hosted, no-auth — admin / moderator / support / third-party-API-consumer journeys do not exist for this product shape and are not modelled. The four journeys below cover all real interactions with V1: the builder using the product (Journeys 1–2), a peer evaluating it via demo (Journey 3), and the builder-as-future-developer extending it post-V1 (Journey 4 — validates architectural success criteria, not user-facing features).

---

### Journey 1 — Primary User: The Calm Tuesday (Happy Path)

**Persona:** Al, a software engineer. Has 47 things on his mind across work, side projects, household admin, and "stuff to read later." Has burned through Todoist, Things, OmniFocus, and Apple Reminders — each abandoned for the same reason: opening the app feels worse than not opening it. The list of unchecked items is a list of failures.

**Opening Scene.** Tuesday 8:47am, at his desk. Coffee in hand. He has three things floating in his head: *finish the budget review (today)*, *call the dentist (any morning, business hours)*, *fix the kitchen drawer (whenever, but only matters at home)*. He opens todomad on his laptop.

**Rising Action.** He captures all three quickly. Budget review: start_date=today, no time window, no device constraint. Dentist call: no start date, time_window=morning, device=phone. Drawer: no start date, no window, device=desktop *(weak proxy for "at home" — todomad's device tag is the closest thing V1 supports, and he accepts the imprecision).* He doesn't agonize over the constraints — fields are simple enough that capture stays fast.

**Climax.** 2:17pm. He picks up his phone in line for lunch. Opens todomad. The Now view shows: nothing. (Budget review needs his desktop and concentration; dentist call window has passed; drawer needs being at home + desktop.) For half a second this feels weird — *aren't there always tasks?* — and then the absence registers as correct. He's not at his desk. There's nothing he could action right now from his phone in a lunch line. The empty list is honest.

**Resolution.** That evening, kitchen, laptop open. Now view shows the drawer task. He fixes the drawer, marks it done. Two tasks completed today, one rolled. No guilt. No streak broken. The list never lied to him.

**This journey reveals capabilities:**
- Fast task capture with three context fields (CRUD on tasks)
- Predicate-driven Now view that respects all three constraints with logical AND
- Browser-local-time as authoritative clock; device detection auto-resolves
- The "honest empty state" is not a bug — Now view must be willing to show zero results

---

### Journey 2 — Primary User: The Missing Task (Trust Path)

**Persona:** Same Al, three weeks in. todomad has earned daily-use status. He's stopped second-guessing the Now view. *Almost.*

**Opening Scene.** Wednesday 10:12am, at his desk. He's about to context-switch into deep work. He opens todomad to remind himself what's queued. Now view shows two tasks. He could swear there was a third — *"reply to Sam re: Q3 plan"* — but it's not there.

**Rising Action.** Brief flicker of distrust. *"Did the app drop it? Did I forget to save?"* This is the moment that kills products like todomad — if suppression can't be inspected, it's indistinguishable from data loss, and the user falls back to a system they can audit (like a paper list, or back to Todoist).

**Climax.** He opens Upcoming. The Sam task is right there, grouped under Wednesday, with a chip: `evening only`. He remembers — he set it as `evening` because reading Q3 strategy needs decompressed brain. The chip restores the entire mental model in one glance. *Right. Of course.*

**Resolution.** He closes Upcoming. Returns to deep work. Distrust resolved in under 5 seconds, no intervention required. The product passed the trust test silently.

**This journey reveals capabilities:**
- **Reason chip on every hidden row in Upcoming view** (not just some — every single one)
- Reason chip text must be specific enough to instantly recall *why* (`evening only`, not just `hidden`)
- Upcoming view must be browsable from any state without losing place in Now view
- Chips are the entire trust mechanism — failure mode: a task hidden without a reason chip = product failure

---

### Journey 3 — Demo Viewer: The 60-Second Convert

**Persona:** Sam, a peer engineer at a casual dev meetup. Five minutes ago, hadn't heard of todomad. Skeptical: *"Another todo app? In 2026? Really?"* Has used Things, Todoist, briefly Motion (canceled subscription).

**Opening Scene.** Al pulls out his laptop. *"I built this in a day, want to see?"* Sam: *"Sure, what's the pitch?"* Al: *"It's a todo app that hides tasks you can't do right now."* Sam: *"...like a filter?"* Al: *"Watch."*

**Rising Action.** Al opens todomad. Empty. Adds three tasks live: *finish slides* (start = tomorrow), *call mom* (no date, evening only, phone), *deploy* (no date, no window, desktop). Now view: shows *deploy*. Hides the others. *"OK,"* says Sam, *"nothing weird yet, those are filters."*

**Climax.** Al clicks the demo affordance, sets simulated time to 8pm, simulated device to phone. The Now view changes in front of Sam: *call mom* now visible. *deploy* is gone. *"Wait."* Al clicks back to morning, desktop. *deploy* returns. *"Wait, the filter changes when context changes? Every task has its own conditions?"* Al opens Upcoming, scrolls. Reason chips on every row: `tomorrow`, `evening only`, `desktop only`. Sam stares.

**Resolution.** Sam: *"So the default view is just... what I can do right now? And if I'm wondering where something is, I check Upcoming and it says why?"* Al: *"That's the whole product."* Sam: *"That's the whole product?"* Al: *"That's the whole product."* Sam, scrolling through, quietly: *"Where do I get this?"*

**This journey reveals capabilities:**
- **Demo-time affordance** for overriding `now` and current device — promotes from "Should" to load-bearing if this journey is to work without dev tools (otherwise demo falls back to passed start dates + dev-tool device toggle)
- The demo flow is *the* validation of the differentiator; if the demo doesn't land in 60 seconds, the product hasn't proven its core hypothesis
- Reason chips must be terse enough to read at a glance (`evening only`, not `This task is hidden because the time of day is outside its allowed window of evening (18:00–23:00)`)

---

### Journey 4 — Future Developer: Adding Calendar Suppression (Architectural Validation)

**Persona:** Al, six weeks post-V1. todomad has stuck. He wants to add calendar busy/free as a fourth suppression condition — if a meeting blocks the next 30 minutes, hide tasks tagged `deep-work`.

**Opening Scene.** He opens the codebase, expecting a multi-file refactor.

**Rising Action.** He finds `is_actionable(task, now, device)` exactly where the brief said it would be. Adds a `now.busy_until` field. Adds a new clause: `if task.requires_focus and now.busy_until > now.time + 30min: return False`. Adds a schema migration for `task.requires_focus`. Adds a chip mapping for `meeting blocks focus`. Done.

**Climax.** He runs the existing acceptance tests. They pass. He writes new acceptance tests for the new clause. No other code changed. Repository layer untouched. JSON API got one new optional field. Web FE got one new chip mapping.

**Resolution.** Calendar integration was three files and one schema migration. The architecture seams from V1 held under real extension pressure.

**This journey reveals capabilities — but as architectural acceptance tests, not user-facing features:**
- The predicate must be a single named function with a stable signature
- The repository layer must absorb all task queries (no inline SQL elsewhere)
- The JSON API must be additive-friendly (new fields, no breaking renames)
- The reason-chip vocabulary must be extensible without touching view rendering

---

### Journey Requirements Summary

Across the four journeys, the V1 capability set required is:

- **Capture & edit** of tasks with three context fields (start_date, time_window, device)
- **Now view** as default surface, predicate-filtered
- **Upcoming view** with infinite scroll, day-grouped, **reason chip on every hidden row**
- **Honest empty state** (Now view must show zero gracefully, never substitute "all tasks")
- **Demo affordance** (simulated now + device override) — promoted to MVP-adjacent on strength of Journey 3
- **Browser-local-time** clock, **page-load refresh** model
- **Architectural seams** (predicate function, repository, JSON API contract) — validated by Journey 4 even though it's not V1 user-facing

Journeys 1–3 inform user-facing requirements. Journey 4 informs architectural acceptance criteria for the technical-success metric.

## Web Application — Specific Requirements

### Project-Type Overview

todomad's V1 frontend is a single web application — the only consumer of the JSON API in V1, but architecturally one of many possible consumers. Tech stack is intentionally boring: no framework prescribed at the PRD level, no bleeding-edge web platform features required. The product's identity comes from its predicate semantics and the Now/Upcoming view design — not from technical novelty.

### Technical Architecture Considerations

**Architecture style.** *Open question, architect's call.* The brief does not pin SPA vs MPA. Both are viable within the one-day timebox. The choice should follow whichever makes "fast task capture" and "Now/Upcoming view toggle" feel snappiest within the time budget. Either way, the **frontend must consume the JSON API** — no server-rendered HTML coupled to a backend templating engine, because future frontends (CLI, Raycast, native mobile) need the same API contract.

**Client-side state model — page-load refresh, not live updates.** This is non-negotiable, pinned by the brief. No websockets, no polling, no live clock-tick re-render. *"If you load at 11:59:59 a morning task is visible; reload at 12:00:00 and it's gone."* The frontend is a pure rendering of server-computed predicate results at page-load time. This dramatically simplifies the frontend (no reactive state subscriptions for the predicate) and is the right complexity profile for a one-day build.

**Browser support.** Latest stable Chrome, Firefox, Safari. No IE, no legacy. No formal compatibility matrix. The user controls their own browser; brittleness on edge browsers is acceptable for V1.

**Time and device sourcing — both come from the client.** Browser-local-time as authoritative clock. Device detection via UA hint + viewport-width threshold; settings override or manual selector when ambiguous. The server never asks "what time is it" or "what device is this" — it always receives `now` and `device` from the client request. Time-zone behavior is therefore trivially correct.

**No SEO. No accessibility tier. No public-hosting concerns.** Explicitly out of scope for V1. Self-hosted single-user product; deployment posture is loopback or private network. The architect should *not* spend time on meta tags, Open Graph, sitemaps, WCAG compliance, or hosting hardening for V1. These are V2+ concerns gated on the auth + multi-user feature.

### JSON API Contract — The Durable Artifact

The JSON API is the only frontend/backend interface. No shared models, no server-rendered HTML, no GraphQL, no RPC framework. Plain JSON over HTTP.

The web FE in V1 is the *first* consumer of this API; it is not the *only* consumer the API is designed for. The architect should:

- Treat API breaking changes as breaking changes for *future* frontends, not just the current one
- Resist conveniences that couple the API to a specific frontend's needs (e.g., view-shaped responses, embedded HTML, FE-specific error formats)
- Make the API additive-friendly (new optional fields, new endpoints) so future suppression conditions (calendar, location) don't require versioning

**API surface (high-level — endpoint specs are the architect's deliverable):**
- Tasks: list (with predicate-evaluation results + reason chips), create, update, complete, delete
- Settings: get/set (device override, custom labels, etc.)
- Export: full task dump as JSON (Growth feature)

The list endpoint must return enough information to render *both* the Now view (filtered + reasons elided) and the Upcoming view (all tasks + reason chips for hidden ones), without a second round-trip. That's a load-bearing API design constraint.

### Implementation Considerations

**Demo-time affordance — design decision.** Implemented as an always-visible "demo controls" panel, collapsed by default (FR34). Single-user product, user is the demo-er, no audience to hide controls from — so URL-parameter and settings-toggle alternatives were rejected on discoverability grounds. Collapsed-by-default eliminates the visual cost of always-on.

**Reason-chip wording — vocabulary locked for V1.** Specific text for each chip is small but UX-loaded. V1 vocabulary (also formalized in FR25–FR27):

- Hidden by `start_date` in future: `starts {weekday}` (e.g., `starts Mon`) — chosen over `hidden until Mon` because *"starts"* anchors the user's mental model on the task, not the suppression
- Hidden by `time_window`: `{window} only` (e.g., `evening only`, `morning only`) — short, lowercase, terminal
- Hidden by `device`: `{device} only` (e.g., `desktop only`, `phone only`) — same shape as window for visual rhyme
- Multiple suppressions: show the *first-failing* condition only (precedence: device > window > start_date) — keeps chips terse, full reason available on hover/tap if architect chooses

Chip text is part of the trust mechanic. Architect should lock this vocabulary into a constant, not let it drift across components.

## Project Scoping & Risk Strategy

### MVP Strategy & Philosophy

**Approach: Experience MVP.** todomad is not a problem-solving MVP (the problem is well-understood, plenty of todo apps "solve" it) and not a revenue or platform MVP (no commercial model, no third-party builders). The MVP succeeds by *delivering an experience the builder hasn't gotten elsewhere*: a calm default surface with explainable suppression. The success metrics (60-second demo + 7-day daily-use) are direct measures of whether the experience landed, not whether features shipped.

**Resource Requirements:** 1 developer (the builder), ~8 working hours. No team, no review cycles, no stakeholders. This is both a hard constraint and a feature — the entire workflow (brief → PRD → architecture → sprint → dev) must compress into a single working day, which is also the BMad-method validation goal.

### Scope Reference

The feature scope is already defined in the [Product Scope](#product-scope) section above:

- **MVP** = the brief's "Must" list (predicate-driven Now/Upcoming, three context fields, JSON API, SQLite, browser-local-time)
- **Growth** = the brief's "Should" list (custom device label, demo affordance, JSON export) — with named drop-if-tight fallbacks
- **Vision** = the brief's deferred V2+ list (recurring tasks, auth, calendar, more conditions, multi-frontend)
- **Anti-Features** = explicitly rejected (AI auto-scheduling, notifications, collaboration, energy/weather)

The four-tier scope is **user-defined in the brief**, not invented in this step. Drop-if-tight fallbacks are pre-committed to: builder does not need to make new decisions mid-build if time runs short.

### Risk Mitigation Strategy

**Technical Risk: predicate semantics off-by-one.**
The predicate is the entire product. Edge cases (interval boundary inclusivity, "no constraint" defaults, multi-condition AND, page-load refresh) are load-bearing. Wrong semantics = silent product failure (user trusts the empty space, but the empty space lies).
**Mitigation:** The brief's 7 acceptance scenarios become test cases verbatim, written before the predicate is implemented. If the tests pass, the predicate is shipped; if any test fails, no shipping until fixed. This is a non-negotiable acceptance gate, not a quality bar.

**Technical Risk: one-day timebox overrun.**
8 hours is tight. New requirements pulled in during build can blow the day. Adding "just one more thing" mid-build is the most likely failure mode.
**Mitigation:** Drop-if-tight ranking is pre-committed. When the day's halfway through and Must items aren't done, Should items are dropped without re-discussion. The cut list is decided now, not under pressure later. Every Should item has a named fallback path (already documented in Product Scope) so dropping is graceful, not catastrophic.

**Market Risk: not applicable.**
todomad has no market, no users beyond the builder, no commercial validation requirement. Market validation is reframed as builder-self-validation: the 7-day daily-use test is the entire market signal in V1.

**Resource Risk: solo developer fatigue / context loss.**
8 hours of focused build work is plausible but not trivial. A multi-day stretch with context reload between sessions risks design drift.
**Mitigation:** PRD + architecture + sprint plan all pre-baked into the same day's session, so the builder enters dev with a complete spec in working memory. The BMad workflow itself is the mitigation. If session interruption happens, the PRD's pinned semantics (predicate, reason chips, API contract) are explicit enough to resume cold.

**Architecture Risk: V1 ships features but breaks the seams.**
Cutting corners during the timebox could mean repository-layer logic leaks into route handlers, predicate logic gets duplicated in the FE, etc. This would silently fail the technical-success criterion (Journey 4) without anyone noticing until a V2 feature is attempted.
**Mitigation:** The Journey 4 architectural acceptance tests are documented as explicit success criteria. The architect's deliverable should include a "is the seam intact?" checklist that gets verified before V1 ships, not after.

### Release Mode

**Single release.** V1 ships once, evaluated against the success criteria, then either continues into V2 (recurring tasks first) or doesn't. There is no staged rollout, no beta, no feature flagging. *(Phasing of features within V1 — Must/Should/Drop — is documented in Product Scope but is not a release strategy; it is a within-day cut-list ranking.)*

## Functional Requirements

The functional requirements below are the **capability contract** for V1. Every feature in V1 must trace to one of these. Anything not listed here is not in V1 unless explicitly added by amendment.

### Task Management

- **FR1:** User can create a task with a title (required) and optional context fields.
- **FR2:** User can edit any field of an existing task at any time.
- **FR3:** User can mark a task as complete, and can revert a completed task back to incomplete.
- **FR4:** User can permanently delete a task.
- **FR5:** Each task has three optional context fields: `start_date`, `time_window`, `device`.
- **FR6:** `start_date` accepts a single date value or null. Null means "no start-date constraint."
- **FR7:** `time_window` accepts a single-select value from the named window vocabulary (`morning`, `afternoon`, `evening`) or null. Null means "no time-window constraint."
- **FR8:** `device` accepts one of `phone`, `desktop`, or `any`. The value `any` means "no device constraint."
- **FR9:** Incomplete tasks remain in the system indefinitely; the system does not auto-archive, auto-fail, or pressure-rollover incomplete tasks.

### Predicate Evaluation

- **FR10:** System evaluates a single canonical actionability predicate of shape `is_actionable(task, now, device) -> bool` for every task at every render request.
- **FR11:** The predicate returns true if and only if all three context conditions pass (logical AND across `start_date`, `time_window`, `device`).
- **FR12:** A task with all three context fields unset (or `device = any`) is always actionable.
- **FR13:** `time_window` uses inclusive-start, exclusive-end interval semantics. At 12:00:00 sharp, a `morning` task is no longer actionable.
- **FR14:** The predicate evaluates against `now` and `device` values supplied by the client request, not against a server-side clock or server-side device detection.
- **FR15:** Hard-coded V1 time windows: `morning` = 06:00–12:00, `afternoon` = 12:00–18:00, `evening` = 18:00–23:00.

### Now View

- **FR16:** Now view is the application's default landing surface.
- **FR17:** Now view displays only tasks for which the predicate evaluates true at page-load time.
- **FR18:** Now view renders an honest empty state when zero tasks are actionable. It does NOT fall back to showing all tasks, suggested tasks, or any non-actionable substitute.
- **FR19:** User can mark a task complete directly from Now view without navigating away.
- **FR20:** Now view computes the predicate at page-load only. There is no live re-evaluation while the page is open (no clock-tick refresh, no websocket updates).

### Upcoming View

- **FR21:** User can navigate from Now view to Upcoming view and back without losing scroll position or state.
- **FR22:** Upcoming view displays all tasks (both actionable and non-actionable), grouped by day, in chronological order.
- **FR23:** Upcoming view supports infinite scroll across forward dates (Todoist-style).
- **FR24:** Every non-actionable task in Upcoming view displays a reason chip explaining why it is hidden from Now.
- **FR25:** Reason chip vocabulary follows V1 conventions: `starts {weekday}`, `{window} only`, `{device} only`.
- **FR26:** When a task is non-actionable by multiple conditions, the chip displays the *first-failing* condition only, using precedence: device > time_window > start_date.
- **FR27:** No non-actionable task may appear in Upcoming view without a reason chip. (A chip-less suppression is a defect.)

### Time & Device Context

- **FR28:** System uses browser-local-time as the authoritative `now` value supplied to the predicate.
- **FR29:** System auto-detects the user's current device class (`phone` or `desktop`) using user-agent and viewport-width signals.
- **FR30:** User can manually override the auto-detected device class via a settings control. *(Growth — drop-if-tight: ship auto-detect only.)*
- **FR31:** User can define a custom label for their device class (e.g., displaying "iPhone" instead of "phone"). *(Growth — drop-if-tight: ship default labels only.)*

### Demo Affordance

- **FR32:** User can override the simulated `now` time used by the predicate via demo controls. *(Growth — promoted from Should toward MVP-adjacent on strength of Journey 3; drop-if-tight: demo with already-passed start dates and dev-tool device toggle.)*
- **FR33:** User can override the simulated device class used by the predicate via the same demo controls.
- **FR34:** Demo controls are always present in the UI but collapsed by default; expanding them does not navigate away from the current view.

### Data Persistence & Export

- **FR35:** System persists all tasks across browser sessions and server restarts.
- **FR36:** System persists user settings (device override, custom labels) across sessions.
- **FR37:** User can export all tasks as a single JSON file with one click. *(Growth.)*

## Non-Functional Requirements

NFRs below cover only the quality attributes that meaningfully apply to V1. Categories not listed (scalability, third-party integration, multi-tenant safety) are explicit non-requirements at the V1 single-user, self-hosted scope.

### Performance

V1 has no live re-render and no concurrency, so traditional performance budgets don't apply. The performance bar is *perceptive*, not numeric:

- **NFR-P1:** Task capture (from click-new-task to task persisted and visible in Upcoming) feels instantaneous to the user — no observable lag on a modern laptop or phone.
- **NFR-P2:** Now view first paint after page load completes within ~500ms for typical V1 task counts (hundreds of tasks). If exceeded, the architect should investigate before shipping.
- **NFR-P3:** Predicate evaluation is not a bottleneck. For task counts <10k, predicate evaluation across the full set is negligible (<10ms total).
- **NFR-P4:** No concurrent-user performance requirements exist (single-user product).

### Security & Data Privacy

V1 has no authentication, no authorization, and no encryption beyond what the deployment platform provides. These are deliberate V1 choices, not deferred work. The NFRs below document the chosen posture and its hard limits:

- **NFR-S1:** Stated V1 security posture: *"Anyone with network access to the URL can read, create, modify, and delete tasks."* This is acceptable for the V1 single-user self-hosted use case.
- **NFR-S2:** V1 MUST be deployed only to loopback (127.0.0.1) or a private network the user controls. Public-internet deployment of V1 is an unsupported configuration. *(Documenting this protects future-user from accidentally exposing tasks.)*
- **NFR-S3:** Adding a shared-secret token before public deployment is a minimum prerequisite — but is **out of V1 scope**. Public hosting is gated on the V2 auth + multi-user feature.
- **NFR-S4:** Task content may contain personal information (calendar entries, errands, names). V1 makes no encryption-at-rest commitment; the user accepts that the SQLite file on disk is plaintext. JSON export inherits this property.
- **NFR-S5:** No PII leaves the user's machine. No telemetry, no analytics, no error reporting to a remote service in V1.

### Reliability & Data Stewardship

The brief explicitly chose "no backups by design." This is not a forgotten NFR; it's a deliberate posture:

- **NFR-R1:** Single SQLite file is the single source of truth. No replication, no sync, no automated backups.
- **NFR-R2:** Data-loss mitigation is the user's responsibility. The Growth-tier JSON export feature (FR37) is the only built-in data-portability tool.
- **NFR-R3:** Server restart must not corrupt or lose persisted task or settings data (i.e., transactional writes for any state-changing operation).
- **NFR-R4:** Concurrent write conflict handling is not required. The combination of single-user + page-load refresh model means concurrent conflicting edits to the same task are extremely rare in practice; last-write-wins is acceptable.

### Architectural Cleanliness (Technical Success Quality Attribute)

Journey 4 establishes that V1 must ship with intact architectural seams. These are not performance attributes — they're structural quality attributes that the technical-success criterion depends on. Each one is testable:

- **NFR-A1:** All task data access (reads and writes) routes through a single repository module. No inline SQL in route handlers, controllers, view code, or any other layer. *Test: grep for SQL keywords outside the repository module — should return zero matches in non-test code.*
- **NFR-A2:** The actionability predicate exists as a single named function `is_actionable(task, now, device)` with a stable signature. New suppression conditions (post-V1) extend this function, not the application surface. *Test: search for actionability/visibility logic outside this function — should return zero matches.*
- **NFR-A3:** A `current_user()` function exists and is called by every operation that will eventually be user-scoped. In V1 it returns a singleton; in V2 it returns the authenticated user. *Test: when auth lands, only `current_user()` and a schema migration require changes.*
- **NFR-A4:** The frontend communicates with the backend exclusively via JSON over HTTP. No shared models, no server-rendered HTML coupled to backend templates, no GraphQL, no RPC framework. *Test: a CLI consumer can be built using only the JSON API documentation, with no backend changes required.*
- **NFR-A5:** The reason-chip vocabulary lives in a single shared constant (frontend or shared module). Chip text never appears as a string literal in view-rendering code.
- **NFR-A6:** API design is additive-friendly: new fields are optional, new endpoints are additive, breaking renames are forbidden in V1's contract. *Test: adding a `requires_focus` task field and a `meeting blocks focus` reason chip should require zero changes to existing endpoints' shapes.*

### Accessibility

Single-user self-hosted product; no formal accessibility tier (e.g., WCAG 2.1 AA) is required for V1. However, basic semantic HTML hygiene is expected because it makes the code better and costs nothing:

- **NFR-X1:** Use semantic HTML elements appropriately (headings hierarchical, buttons for actions, anchors for navigation, form labels associated with inputs).
- **NFR-X2:** Keyboard-only operation for Now/Upcoming view is supported via browser-default behaviors. No custom keyboard event handling is required for V1.
- **NFR-X3:** No screen reader testing, no high-contrast theme, no formal a11y audit required for V1. These are V2+ concerns gated on the multi-user feature.
