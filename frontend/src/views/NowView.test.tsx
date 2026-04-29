import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'

vi.mock('../api', () => ({
  ApiError: class extends Error {
    status: number
    body: string
    constructor(status: number, body: string) {
      super(`API ${status}: ${body}`)
      this.status = status
      this.body = body
    }
  },
  fetchTasks: vi.fn(),
  createTask: vi.fn(),
  updateTask: vi.fn(),
  deleteTask: vi.fn(),
}))
vi.mock('../context', () => ({
  computeNow: vi.fn(() => '2026-04-29T14:00:00'),
  computeDevice: vi.fn(() => 'desktop' as const),
}))

import { NowView } from './NowView'
import { createTask, deleteTask, fetchTasks, updateTask } from '../api'
import type { TaskResponse } from '../api'
import { computeDevice, computeNow } from '../context'

const actionable: TaskResponse = {
  id: 1,
  user_id: 1,
  title: 'actionable now',
  start_date: null,
  time_window: null,
  device: 'any',
  completed: false,
  created_at: '',
  updated_at: '',
  is_actionable: true,
  reason_chip: null,
}

const suppressed: TaskResponse = {
  ...actionable,
  id: 2,
  title: 'morning only — suppressed',
  is_actionable: false,
  reason_chip: 'morning only',
}

const completed: TaskResponse = {
  ...actionable,
  id: 3,
  title: 'already done',
  completed: true,
}

describe('NowView', () => {
  beforeEach(() => {
    vi.mocked(fetchTasks).mockReset()
    vi.mocked(createTask).mockReset()
    vi.mocked(updateTask).mockReset()
    vi.mocked(deleteTask).mockReset()
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  it('fetches with computeNow/computeDevice on mount', async () => {
    vi.mocked(fetchTasks).mockResolvedValueOnce([])
    render(<NowView />)
    await waitFor(() => expect(fetchTasks).toHaveBeenCalled())
    expect(fetchTasks).toHaveBeenCalledWith(
      '2026-04-29T14:00:00',
      'desktop',
      expect.any(AbortSignal),
    )
    expect(computeNow).toHaveBeenCalled()
    expect(computeDevice).toHaveBeenCalled()
  })

  it('renders an honest empty state when no actionable tasks exist', async () => {
    vi.mocked(fetchTasks).mockResolvedValueOnce([suppressed, completed])
    render(<NowView />)
    expect(await screen.findByText(/nothing actionable right now/i)).toBeInTheDocument()
    // Should NOT fall back to all tasks (FR18).
    expect(screen.queryByText(/morning only — suppressed/)).not.toBeInTheDocument()
    expect(screen.queryByText(/already done/)).not.toBeInTheDocument()
  })

  it('filters to only is_actionable && !completed tasks', async () => {
    vi.mocked(fetchTasks).mockResolvedValueOnce([actionable, suppressed, completed])
    render(<NowView />)
    expect(await screen.findByText('actionable now')).toBeInTheDocument()
    expect(screen.queryByText(/morning only — suppressed/)).not.toBeInTheDocument()
    expect(screen.queryByText(/already done/)).not.toBeInTheDocument()
  })

  it('does not render reason chips even when present on actionable response (chips are Epic 2 only)', async () => {
    vi.mocked(fetchTasks).mockResolvedValueOnce([
      { ...actionable, reason_chip: 'phone only' },
    ])
    render(<NowView />)
    await screen.findByText('actionable now')
    expect(screen.queryByText('phone only')).not.toBeInTheDocument()
  })

  it('re-fetches after a complete mutation', async () => {
    vi.mocked(fetchTasks).mockResolvedValueOnce([actionable]).mockResolvedValueOnce([])
    vi.mocked(updateTask).mockResolvedValueOnce({ ...actionable, completed: true })

    render(<NowView />)
    fireEvent.click(await screen.findByRole('button', { name: /complete/i }))
    await waitFor(() =>
      expect(updateTask).toHaveBeenCalledWith(1, { completed: true }),
    )
    await waitFor(() => expect(fetchTasks).toHaveBeenCalledTimes(2))
  })

  it('aborts the prior fetch when a new mutation triggers a refetch', async () => {
    // First mount fetch resolves immediately.
    vi.mocked(fetchTasks)
      .mockResolvedValueOnce([actionable])
      .mockResolvedValueOnce([{ ...actionable, completed: true }])
    vi.mocked(updateTask).mockResolvedValueOnce({ ...actionable, completed: true })

    render(<NowView />)
    fireEvent.click(await screen.findByRole('button', { name: /complete/i }))
    await waitFor(() => expect(fetchTasks).toHaveBeenCalledTimes(2))

    // Each call carried its own AbortSignal (proves we created a fresh
    // controller per refetch rather than reusing).
    const firstSignal = vi.mocked(fetchTasks).mock.calls[0][2]
    const secondSignal = vi.mocked(fetchTasks).mock.calls[1][2]
    expect(firstSignal).toBeInstanceOf(AbortSignal)
    expect(secondSignal).toBeInstanceOf(AbortSignal)
    expect(firstSignal).not.toBe(secondSignal)
    // First signal was aborted when the second fetch started.
    expect(firstSignal?.aborted).toBe(true)
  })

  it('shows a loading state while fetching', () => {
    vi.mocked(fetchTasks).mockImplementation(() => new Promise(() => undefined))
    render(<NowView />)
    expect(screen.getByText(/loading/i)).toBeInTheDocument()
  })
})
