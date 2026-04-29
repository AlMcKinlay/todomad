// One row in the Now view. Three affordances: complete, edit (inline), delete
// (with two-step inline confirm — never `window.confirm` because it blocks the
// test runner). On edit save, only the changed fields are sent to the parent.
//
// Note: V1 does not expose "clear context field to null". Once a context field
// is set, the user can change it to another value but not unset back to null.
// This is documented in the story as a V1 limitation tied to the BE PATCH
// `exclude_none=True` behaviour.

import { useEffect, useState } from 'react'

import type { Device, TaskResponse, TaskUpdate, TimeWindow } from '../api'

type Props = {
  task: TaskResponse
  onComplete: (id: number) => void
  onDelete: (id: number) => void
  onEdit: (id: number, delta: TaskUpdate) => void
}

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

const CONFIRM_TIMEOUT_MS = 3000

export function TaskRow({ task, onComplete, onDelete, onEdit }: Props) {
  const [editing, setEditing] = useState(false)
  const [confirmingDelete, setConfirmingDelete] = useState(false)

  // Auto-cancel the delete confirmation if the user doesn't follow through.
  useEffect(() => {
    if (!confirmingDelete) return
    const timer = window.setTimeout(() => setConfirmingDelete(false), CONFIRM_TIMEOUT_MS)
    return () => window.clearTimeout(timer)
  }, [confirmingDelete])

  if (editing) {
    return (
      <EditingRow
        task={task}
        onCancel={() => setEditing(false)}
        onSave={(delta) => {
          setEditing(false)
          onEdit(task.id, delta)
        }}
      />
    )
  }

  const handleDeleteClick = () => {
    if (confirmingDelete) {
      // Don't reset confirmingDelete here: the parent's refetch will unmount
      // this row, so a setState would race the unmount.
      onDelete(task.id)
    } else {
      setConfirmingDelete(true)
    }
  }

  return (
    <article className="task-row">
      <h3 className="task-row__title">{task.title}</h3>
      <dl className="task-row__meta">
        {task.start_date && (
          <>
            <dt>Starts</dt>
            <dd>{task.start_date}</dd>
          </>
        )}
        {task.time_window && (
          <>
            <dt>When</dt>
            <dd>{task.time_window}</dd>
          </>
        )}
        {task.device !== 'any' && (
          <>
            <dt>Device</dt>
            <dd>{task.device}</dd>
          </>
        )}
      </dl>
      <div className="task-row__actions">
        <button type="button" onClick={() => onComplete(task.id)}>
          Complete
        </button>
        <button type="button" onClick={() => setEditing(true)}>
          Edit
        </button>
        <button
          type="button"
          onClick={handleDeleteClick}
          aria-pressed={confirmingDelete}
          className={confirmingDelete ? 'task-row__delete--confirm' : undefined}
        >
          {confirmingDelete ? 'Confirm delete?' : 'Delete'}
        </button>
      </div>
    </article>
  )
}

type EditingProps = {
  task: TaskResponse
  onSave: (delta: TaskUpdate) => void
  onCancel: () => void
}

function EditingRow({ task, onSave, onCancel }: EditingProps) {
  const [title, setTitle] = useState(task.title)
  const [startDate, setStartDate] = useState(task.start_date ?? '')
  const [timeWindow, setTimeWindow] = useState<'' | TimeWindow>(task.time_window ?? '')
  const [device, setDevice] = useState<Device>(task.device)

  const buildDelta = (): TaskUpdate => {
    const delta: TaskUpdate = {}
    const trimmed = title.trim()
    if (trimmed && trimmed !== task.title) delta.title = trimmed
    // V1 limitation: only forward NEW non-null values; null-clear is silently
    // dropped server-side, so don't even try.
    if (startDate && startDate !== (task.start_date ?? '')) delta.start_date = startDate
    if (timeWindow && timeWindow !== (task.time_window ?? '')) delta.time_window = timeWindow
    if (device !== task.device) delta.device = device
    return delta
  }

  const trimmedTitle = title.trim()
  const titleEmpty = !trimmedTitle

  const handleSubmit = () => {
    if (titleEmpty) return
    const delta = buildDelta()
    if (Object.keys(delta).length === 0) {
      onCancel()
      return
    }
    onSave(delta)
  }

  return (
    <article className="task-row task-row--editing" aria-label={`Edit task ${task.title}`}>
      <label className="task-row__field">
        <span>Title</span>
        <input
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          required
          maxLength={500}
          aria-invalid={titleEmpty}
        />
      </label>
      <label className="task-row__field">
        <span>Start date</span>
        <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
      </label>
      <label className="task-row__field">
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
      <label className="task-row__field">
        <span>Device</span>
        <select value={device} onChange={(e) => setDevice(e.target.value as Device)}>
          {DEVICES.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </label>
      {titleEmpty && (
        <div role="alert" className="task-row__error">
          Title cannot be empty.
        </div>
      )}
      <div className="task-row__actions">
        <button type="button" onClick={handleSubmit} disabled={titleEmpty}>
          Save
        </button>
        <button type="button" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </article>
  )
}
