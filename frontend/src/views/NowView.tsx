// Now view — the default landing surface (FR16). Shows only tasks where
// `is_actionable === true && completed === false`. Honest empty state when
// nothing matches; never falls back to all tasks (FR18). Re-fetch on every
// mutation per the page-load refresh model (FR20).
//
// Race protection: a single `AbortController` per fetch operation, held in a
// ref so that any new fetch (mount, mutation refetch, unmount cleanup) aborts
// the prior in-flight request before issuing a fresh one. The mount-effect's
// cleanup also aborts. This prevents overlapping `fetch`es from racing on
// rapid Complete/Delete clicks (last-resolved-wins → stale paint).

import { useCallback, useEffect, useRef, useState } from 'react'

import { ApiError, deleteTask, fetchTasks, isAbortError, updateTask } from '../api'
import type { TaskResponse, TaskUpdate } from '../api'
import { computeDevice, computeNow } from '../context'
import { TaskForm } from '../components/TaskForm'
import { TaskRow } from '../components/TaskRow'

type Status = 'loading' | 'ready' | 'error'

export function NowView() {
  const [tasks, setTasks] = useState<TaskResponse[]>([])
  const [status, setStatus] = useState<Status>('loading')
  const [error, setError] = useState<string | null>(null)
  const fetchControllerRef = useRef<AbortController | null>(null)

  const refetch = useCallback(async () => {
    fetchControllerRef.current?.abort()
    const controller = new AbortController()
    fetchControllerRef.current = controller

    setError(null)
    try {
      const fresh = await fetchTasks(computeNow(), computeDevice(), controller.signal)
      if (controller.signal.aborted) return
      setTasks(fresh)
      setStatus('ready')
    } catch (err) {
      if (isAbortError(err) || controller.signal.aborted) return
      const message = err instanceof ApiError ? err.body : String(err)
      setError(message || 'Failed to load tasks')
      setStatus('error')
    }
  }, [])

  useEffect(() => {
    // Canonical fetch-on-mount: `refetch` triggers `setError(null)` then async
    // setTasks/setStatus once the request resolves. Architecture pins React
    // built-ins only — no Suspense data sources, no react-query — so this is
    // the entry point for data, and the rule's "don't setState in an effect"
    // guidance doesn't have an alternative we can take.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void refetch()
    return () => {
      fetchControllerRef.current?.abort()
      fetchControllerRef.current = null
    }
  }, [refetch])

  const handleCreated = () => {
    void refetch()
  }

  const handleComplete = async (id: number) => {
    try {
      await updateTask(id, { completed: true })
      await refetch()
    } catch (err) {
      if (isAbortError(err)) return
      const message = err instanceof ApiError ? err.body : String(err)
      setError(message || 'Failed to complete task')
    }
  }

  const handleDelete = async (id: number) => {
    try {
      await deleteTask(id)
      await refetch()
    } catch (err) {
      if (isAbortError(err)) return
      const message = err instanceof ApiError ? err.body : String(err)
      setError(message || 'Failed to delete task')
    }
  }

  const handleEdit = async (id: number, delta: TaskUpdate) => {
    try {
      await updateTask(id, delta)
      await refetch()
    } catch (err) {
      if (isAbortError(err)) return
      const message = err instanceof ApiError ? err.body : String(err)
      setError(message || 'Failed to update task')
    }
  }

  // Story 1.3 deliberately kept `completed` out of the predicate; the view
  // combines them. Don't push this back into is_actionable.
  const visible = tasks.filter((t) => t.is_actionable && !t.completed)

  return (
    <section className="now-view" aria-label="Now">
      <h1>Now</h1>
      <TaskForm onCreated={handleCreated} />

      {error && (
        <div role="alert" className="now-view__error">
          {error}
        </div>
      )}

      {status === 'loading' && <p className="now-view__loading">Loading…</p>}

      {status !== 'loading' && visible.length === 0 && (
        <p className="now-view__empty">Nothing actionable right now.</p>
      )}

      {visible.length > 0 && (
        <ul className="now-view__list">
          {visible.map((task) => (
            <li key={task.id}>
              <TaskRow
                task={task}
                onComplete={handleComplete}
                onDelete={handleDelete}
                onEdit={handleEdit}
              />
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
