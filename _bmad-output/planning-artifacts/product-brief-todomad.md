---
title: "Product Brief: todomad"
status: "complete"
created: "2026-04-29T07:42:21Z"
updated: "2026-04-29T08:05:00Z"
inputs: []
---

# Product Brief: todomad

## Executive Summary

It's 9am. You open your todo list and instead of twenty-two items — half of which can't be touched until evening, after a colleague replies, or when you're back at your desk — you see three. The three you can actually do right now.

todomad is a personal todo app built around a single opinionated default: **only show what's actionable right now.** Tasks blocked by a future start date, the wrong time of day, or the wrong device disappear from the main view until reality catches up — and reappear automatically when it does. Anything hidden is visible in a separate "Upcoming" view, with an explicit reason chip on every row, so suppression is delegation, not concealment.

While the productivity category races toward more AI opinion (Motion, Reclaim, Sunsama auto-scheduling your day), todomad races toward less. **The user is always the scheduler; the app is just the filter.** Every existing major todo app — Todoist, Things, OmniFocus, Amazing Marvin — already ships the underlying primitives (defer dates, contexts, tags). None of them make calm-by-default the zero-config experience.

The first version is a one-day, single-user web build serving as both a working personal tool for the builder and a demonstrable artifact of the core idea. Web frontend, JSON API, SQLite — built so additional frontends, auth, and a different database can be added later without a rewrite.

## The Problem

Todo lists become "lists of shame." Open Todoist or Things on a typical morning and you see everything — the report you can't write until your colleague sends data on Thursday, the errand you can only run after work, the deep-focus task that needs your desk and good headphones, the quick reply you can knock out from your phone. They all sit together in one undifferentiated pile.

The cost is real:

- **Decision fatigue** — every time you look at the list, you re-evaluate items you've already decided are blocked.
- **Demotivation** — the list itself becomes the demotivating moment. Length feels insurmountable; finishing feels impossible.
- **Trust erosion** — users start avoiding the app. The thing meant to externalize cognitive load becomes another source of it.

The standard fix is manual filtering: tags, custom views, GTD-style perspectives. But that requires constant configuration discipline most people don't sustain. The few apps that do support deferred tasks (OmniFocus, Things, Amazing Marvin) bury the capability behind perspective configuration, lock it to Apple platforms, or treat it as one option among many rather than the default.

## The Solution

todomad's main view shows exactly the tasks that satisfy three conditions right now (logical AND across the three; an unset field means "no constraint"):

1. **Start date has arrived** — no future-dated tasks bleeding into today.
2. **Current time is inside the task's window** — a task tagged "evening" doesn't appear at 9am.
3. **Current device matches** — a task tagged "desktop only" doesn't appear when you're on your phone.

Anything that fails one of these conditions is hidden from the default view, but never lost. An **Upcoming view** — modeled on Todoist's, infinite scroll grouped by day — shows everything in order. Each hidden row carries a **"reason chip"** (`hidden until Mon`, `evening only`, `desktop only`) so the user always knows *why* a task isn't on the Now view.

The mental model is deterministic and explainable: *"This is hidden because its start date is Monday."* No AI scheduling, no opinions about how the user should spend their day — just a clean, honest filter the user can audit at a glance.

## What Makes This Different

- **Suppression is the zero-config default**, not a power-user perspective. Every competitor exposes the primitives; none make the calm view the out-of-the-box experience.
- **Deterministic, explainable filtering** — the opposite stance of the AI auto-scheduling category, which is currently generating real user fatigue around opinionated, hard-to-correct task placement. Every hidden task wears its reason on its sleeve.
- **Web-first, swap-friendly architecture** — most defer-date apps are Apple-only (OmniFocus, Things). todomad runs anywhere a browser does.
- **Honest about scope as a design principle** — single-user, no auth, no team features, no AI. Restraint isn't a limitation; it's the product.

The honest moat is execution and design opinion, not technology. The primitives are well-known; the default behavior is what's unowned.

## Who This Serves

**Primary user (v1): the builder.** A working professional who lives in a todo app, has multiple device contexts (desk, phone, evening reading chair), and is tired of staring at tasks they can't act on. The "aha moment" is opening todomad at 9am and seeing only the three things that match right now — instead of twenty-two.

If todomad survives daily use as a personal tool, the natural next audiences are GTD-leaning knowledge workers and ADHD-friendly productivity users — both segments where current incumbents underserve the calm-by-default model.

## Success Criteria

For the v1 build, success is bounded and concrete:

- **Demo-ability** — the suppression model can be shown working in under sixty seconds: add three tasks with different conditions, change the simulated time/device, watch the Now view change. *(Implies a demo-time affordance — see open decisions.)*
- **Daily usability check at one week, not two** — the builder uses todomad as primary todo list for one week without falling back to another app, defined as no task logged elsewhere. The two-week test is deferred until recurring tasks land in v2; one week is the realistic v1 bar.
- **Architectural cleanliness** — adding auth, swapping SQLite for Postgres, or adding a second frontend is a clearly bounded change (touching the seams listed in *Technical Approach*), not a rewrite.

Longer-term signals worth watching: time spent on the "Now" view vs. the "Upcoming" view (Now should dominate); proportion of completed tasks actioned the same day they first appeared; rate at which the user manually overrides the filter (high override rate = the model is wrong).

## Scope

**In for v1 (one working day, ~8 hours):**

Ranked Must / Should / Drop-if-tight so the day has a built-in cut-list:

| Rank | Item |
|------|------|
| Must | Create / edit / complete / delete tasks |
| Must | Three context fields per task: start date (date or null), time-of-day window (single-select named window or null), device tag (`phone` / `desktop` / `any`) |
| Must | Now view (default) — predicate-filtered list with reason chips on hidden tasks if shown |
| Must | Upcoming view — Todoist-style infinite scroll grouped by day, every hidden row shows reason chip |
| Must | SQLite single file, JSON API, web FE |
| Must | Browser-local-time as the clock source (no server-side time logic) |
| Must | Hard-coded time-of-day windows: morning 06:00–12:00, afternoon 12:00–18:00, evening 18:00–23:00 |
| Should | Custom device label override in settings (auto-detected default can be renamed) |
| Should | Demo-time affordance: a "set fake current time / device" control for showing the model working |
| Should | JSON export of all tasks (one-click backup) |
| Drop-if-tight | Custom device label (ship auto-detect only) |
| Drop-if-tight | Demo affordance (demo with already-passed start dates and device toggle in dev tools) |

**Worked examples (acceptance tests for the Now view):**

| Scenario | Now view? |
|----------|-----------|
| Task with start date = tomorrow, no other constraints, viewed today | ❌ hidden (start date) |
| Task with no start date, window = morning, viewed at 14:00 | ❌ hidden (window) |
| Task with no start date, window = morning, viewed at 09:00 | ✅ visible |
| Task tagged `desktop`, viewed in mobile browser | ❌ hidden (device) |
| Task with no constraints set | ✅ visible (always) |
| Task with start date = today, window = afternoon, tagged `desktop`, viewed at 14:00 on desktop | ✅ visible |
| Task with start date = today, window = afternoon, tagged `desktop`, viewed at 14:00 on phone | ❌ hidden (device) |

**Out for v1 (deliberately):**

- Auth and multi-user — flexibility designed in via seams (see *Technical Approach*), not built. v1 is intended for self-hosting on the loopback or a private network.
- Team collaboration, sharing, comments
- AI auto-scheduling or task suggestions
- Recurring tasks *(known tension with daily-usability — first v2 candidate)*
- Notifications and reminders
- Native mobile app (browser-on-mobile is fine)
- Projects, sub-tasks, tags beyond the three context fields
- Multiple time windows per task (single-select for v1)
- User-configurable time-of-day windows (hard-coded morning / afternoon / evening for v1)
- Energy levels, weather, calendar integration
- Cross-device sync (single SQLite file on the server is the source of truth)
- Real-time clock-tick refresh of the Now view (refresh on page load only; if it's 11:59 and you load the page at 12:00, the morning task is gone)

## Technical Approach

Brief and high-level — full architecture is the next BMad stage. Stating the seams here so the "additive, not a rewrite" claim is concrete:

- **Repository layer** — all task queries go through a single module. Swapping SQLite for Postgres later means rewriting one file, not the app.
- **`current_user()` function** — returns a singleton user today, returns a real authenticated user when auth lands. Every query that will eventually be user-scoped already calls it.
- **JSON API as the only contract between FE and BE** — the same engine could power a CLI, a Raycast extension, or a native app on day two. *One engine, many surfaces.*
- **Predicate as a single function** — `is_actionable(task, now, device) -> bool` is the heart of the product. Every new condition (calendar busy/free, energy, location) is the same predicate gaining a new clause.
- **Browser-local time** drives the predicate. The server never asks "what time is it" — it asks "given that the client says it's `T` and the device is `D`, what's actionable?" This keeps time-zone behavior trivial.
- **Device detection** — UA hint + viewport width threshold; falls back to settings override or manual selector if ambiguous.

## Vision

If the suppression model proves itself in daily use, the natural evolution is to add new conditions — each one snapping into the same `is_actionable` predicate without changing the rest of the app. **The architecture is the growth story, not the feature surface.** Likely candidates:

- **Recurring tasks** (first v2 priority — needed for the model to handle real-life todo workflows)
- **Calendar busy/free** as another suppression condition (read-only ICS feed, still no AI)
- **Energy levels**, **location**, **dependencies on other tasks**, **who's around**

Beyond conditions, the seams already in v1 enable: multi-user with auth, a native mobile app on the same JSON API, and additional surfaces (CLI, menu-bar widget, browser extension) — *one engine, many surfaces.*

The v1 ambition stays smaller and clearer: prove the default-suppression idea works for one user in one day, with code clean enough to keep building on.
