import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act, fireEvent, render, screen } from '@testing-library/react'

import { TaskRow } from './TaskRow'
import type { TaskResponse, TaskUpdate } from '../api'

const baseTask: TaskResponse = {
  id: 7,
  user_id: 1,
  title: 'sample task',
  start_date: null,
  time_window: 'morning',
  device: 'any',
  completed: false,
  created_at: '2026-04-29 10:00:00',
  updated_at: '2026-04-29 10:00:00',
  is_actionable: true,
  reason_chip: null,
}

describe('TaskRow', () => {
  let onComplete: (id: number) => void
  let onDelete: (id: number) => void
  let onEdit: (id: number, delta: TaskUpdate) => void

  beforeEach(() => {
    onComplete = vi.fn()
    onDelete = vi.fn()
    onEdit = vi.fn()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('renders title and visible context fields', () => {
    render(
      <TaskRow task={baseTask} onComplete={onComplete} onDelete={onDelete} onEdit={onEdit} />,
    )
    expect(screen.getByText('sample task')).toBeInTheDocument()
    expect(screen.getByText(/morning/i)).toBeInTheDocument()
  })

  it('calls onComplete with task id when complete is clicked', () => {
    render(
      <TaskRow task={baseTask} onComplete={onComplete} onDelete={onDelete} onEdit={onEdit} />,
    )
    fireEvent.click(screen.getByRole('button', { name: /complete/i }))
    expect(onComplete).toHaveBeenCalledWith(7)
  })

  it('requires two clicks (within 3s) to delete', () => {
    render(
      <TaskRow task={baseTask} onComplete={onComplete} onDelete={onDelete} onEdit={onEdit} />,
    )
    const deleteBtn = screen.getByRole('button', { name: /delete/i })
    fireEvent.click(deleteBtn)
    expect(onDelete).not.toHaveBeenCalled()
    expect(screen.getByRole('button', { name: /confirm delete/i })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /confirm delete/i }))
    expect(onDelete).toHaveBeenCalledWith(7)
  })

  it('auto-cancels delete confirmation after 3s', () => {
    vi.useFakeTimers()
    render(
      <TaskRow task={baseTask} onComplete={onComplete} onDelete={onDelete} onEdit={onEdit} />,
    )
    fireEvent.click(screen.getByRole('button', { name: /delete/i }))
    expect(screen.getByRole('button', { name: /confirm delete/i })).toBeInTheDocument()
    act(() => {
      vi.advanceTimersByTime(3001)
    })
    expect(screen.queryByRole('button', { name: /confirm delete/i })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^delete$/i })).toBeInTheDocument()
    expect(onDelete).not.toHaveBeenCalled()
  })

  it('calls onEdit with only changed fields on save', () => {
    render(
      <TaskRow task={baseTask} onComplete={onComplete} onDelete={onDelete} onEdit={onEdit} />,
    )
    fireEvent.click(screen.getByRole('button', { name: /edit/i }))

    fireEvent.change(screen.getByLabelText(/title/i), { target: { value: 'renamed' } })
    fireEvent.change(screen.getByLabelText(/device/i), { target: { value: 'phone' } })
    fireEvent.click(screen.getByRole('button', { name: /save/i }))

    expect(onEdit).toHaveBeenCalledWith(7, { title: 'renamed', device: 'phone' })
  })

  it('cancels edit without calling onEdit when no fields change', () => {
    render(
      <TaskRow task={baseTask} onComplete={onComplete} onDelete={onDelete} onEdit={onEdit} />,
    )
    fireEvent.click(screen.getByRole('button', { name: /edit/i }))
    fireEvent.click(screen.getByRole('button', { name: /save/i }))
    expect(onEdit).not.toHaveBeenCalled()
  })

  it('disables Save and surfaces an inline error when the title is cleared', () => {
    render(
      <TaskRow task={baseTask} onComplete={onComplete} onDelete={onDelete} onEdit={onEdit} />,
    )
    fireEvent.click(screen.getByRole('button', { name: /edit/i }))
    fireEvent.change(screen.getByLabelText(/title/i), { target: { value: '   ' } })

    const saveBtn = screen.getByRole('button', { name: /save/i })
    expect(saveBtn).toBeDisabled()
    expect(screen.getByRole('alert')).toHaveTextContent(/title cannot be empty/i)

    fireEvent.click(saveBtn)
    expect(onEdit).not.toHaveBeenCalled()
  })
})
