import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'

import { TaskForm } from './TaskForm'
import type { Task } from '../api'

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
  createTask: vi.fn(),
}))

import { ApiError, createTask } from '../api'

describe('TaskForm', () => {
  let onCreated: (task: Task) => void

  beforeEach(() => {
    onCreated = vi.fn()
    vi.mocked(createTask).mockReset()
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  it('renders all four fields and a submit button', () => {
    render(<TaskForm onCreated={onCreated} />)
    expect(screen.getByLabelText(/title/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/start date/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/time window/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/device/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /add task/i })).toBeInTheDocument()
  })

  it('disables submit when title is empty', () => {
    render(<TaskForm onCreated={onCreated} />)
    expect(screen.getByRole('button', { name: /add task/i })).toBeDisabled()
  })

  it('submits a TaskCreate payload, resets, and notifies parent', async () => {
    const created: Task = {
      id: 1,
      user_id: 1,
      title: 'buy milk',
      start_date: null,
      time_window: 'morning',
      device: 'any',
      completed: false,
      created_at: '',
      updated_at: '',
    }
    vi.mocked(createTask).mockResolvedValueOnce(created)

    render(<TaskForm onCreated={onCreated} />)
    fireEvent.change(screen.getByLabelText(/title/i), { target: { value: 'buy milk' } })
    fireEvent.change(screen.getByLabelText(/time window/i), { target: { value: 'morning' } })
    fireEvent.click(screen.getByRole('button', { name: /add task/i }))

    await waitFor(() => expect(onCreated).toHaveBeenCalledWith(created))
    expect(createTask).toHaveBeenCalledWith({
      title: 'buy milk',
      start_date: null,
      time_window: 'morning',
      device: 'any',
    })
    // Form resets after success.
    expect((screen.getByLabelText(/title/i) as HTMLInputElement).value).toBe('')
  })

  it('strips surrounding whitespace from title before submitting', async () => {
    vi.mocked(createTask).mockResolvedValueOnce({
      id: 1,
      user_id: 1,
      title: 'buy milk',
      start_date: null,
      time_window: null,
      device: 'any',
      completed: false,
      created_at: '',
      updated_at: '',
    })

    render(<TaskForm onCreated={onCreated} />)
    fireEvent.change(screen.getByLabelText(/title/i), { target: { value: '  buy milk  ' } })
    fireEvent.click(screen.getByRole('button', { name: /add task/i }))

    await waitFor(() => expect(createTask).toHaveBeenCalled())
    expect(vi.mocked(createTask).mock.calls[0][0].title).toBe('buy milk')
  })

  it('preserves input and surfaces error message on failure', async () => {
    vi.mocked(createTask).mockRejectedValueOnce(new ApiError(422, 'title required'))

    render(<TaskForm onCreated={onCreated} />)
    fireEvent.change(screen.getByLabelText(/title/i), { target: { value: 'kept' } })
    fireEvent.click(screen.getByRole('button', { name: /add task/i }))

    const alert = await screen.findByRole('alert')
    expect(alert.textContent).toMatch(/title required/)
    expect((screen.getByLabelText(/title/i) as HTMLInputElement).value).toBe('kept')
    expect(onCreated).not.toHaveBeenCalled()
  })
})
