// Task capture form — title (required) + three optional context fields.
// On successful submit, resets to defaults and notifies the parent so it
// can re-fetch (page-load refresh model, FR20). On error, preserves input
// and surfaces an inline message.

import { useState } from 'react'
import type { FormEvent } from 'react'

import { ApiError, createTask } from '../api'
import type { Device, Task, TimeWindow } from '../api'

type Props = { onCreated: (task: Task) => void }

const TIME_WINDOWS: ReadonlyArray<{ value: '' | TimeWindow; label: string }> = [
  { value: '', label: 'Anytime' },
  { value: 'morning', label: 'Morning' },
  { value: 'afternoon', label: 'Afternoon' },
  { value: 'evening', label: 'Evening' },
]

const DEVICES: ReadonlyArray<{ value: Device; label: string }> = [
  { value: 'any', label: 'Any device' },
  { value: 'phone', label: 'Phone' },
  { value: 'desktop', label: 'Desktop' },
]

export function TaskForm({ onCreated }: Props) {
  const [title, setTitle] = useState('')
  const [startDate, setStartDate] = useState('')
  const [timeWindow, setTimeWindow] = useState<'' | TimeWindow>('')
  const [device, setDevice] = useState<Device>('any')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const reset = () => {
    setTitle('')
    setStartDate('')
    setTimeWindow('')
    setDevice('any')
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!title.trim()) return
    setSubmitting(true)
    setError(null)
    try {
      const task = await createTask({
        title: title.trim(),
        start_date: startDate || null,
        time_window: timeWindow || null,
        device,
      })
      reset()
      onCreated(task)
    } catch (err) {
      const message = err instanceof ApiError ? err.body : String(err)
      setError(message || 'Failed to create task')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="task-form" aria-label="New task">
      <label className="task-form__field">
        <span>Title</span>
        <input
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          required
          maxLength={500}
          autoComplete="off"
        />
      </label>

      <label className="task-form__field">
        <span>Start date</span>
        <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
      </label>

      <label className="task-form__field">
        <span>Time window</span>
        <select
          value={timeWindow}
          onChange={(e) => setTimeWindow(e.target.value as '' | TimeWindow)}
        >
          {TIME_WINDOWS.map((opt) => (
            <option key={opt.value || 'anytime'} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </label>

      <label className="task-form__field">
        <span>Device</span>
        <select value={device} onChange={(e) => setDevice(e.target.value as Device)}>
          {DEVICES.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </label>

      <button type="submit" disabled={submitting || !title.trim()}>
        {submitting ? 'Adding…' : 'Add task'}
      </button>

      {error && (
        <div role="alert" className="task-form__error">
          {error}
        </div>
      )}
    </form>
  )
}
