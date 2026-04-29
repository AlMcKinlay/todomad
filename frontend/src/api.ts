// Typed JSON API client. The only frontend module that calls fetch().
//
// Wire format mirrors the BE Pydantic shapes verbatim — snake_case both
// directions, no envelope, ISO 8601 wall-clock datetimes (no Z, no offset).
// Story 1.4 owns the contract; this file is the single FE consumer.

export type TimeWindow = 'morning' | 'afternoon' | 'evening'
export type Device = 'phone' | 'desktop' | 'any'
export type RequestDevice = 'phone' | 'desktop'

export type Task = {
  id: number
  user_id: number
  title: string
  start_date: string | null
  time_window: TimeWindow | null
  device: Device
  completed: boolean
  created_at: string
  updated_at: string
}

export type TaskResponse = Task & {
  is_actionable: boolean
  reason_chip: string | null
}

export type TaskCreate = {
  title: string
  start_date?: string | null
  time_window?: TimeWindow | null
  device?: Device
}

export type TaskUpdate = {
  title?: string
  start_date?: string | null
  time_window?: TimeWindow | null
  device?: Device
  completed?: boolean
}

const BASE_URL = '/api'

export class ApiError extends Error {
  readonly status: number
  readonly body: string

  constructor(status: number, body: string) {
    super(`API ${status}: ${body}`)
    this.name = 'ApiError'
    this.status = status
    this.body = body
  }
}

async function ensureOk(response: Response): Promise<void> {
  if (!response.ok) {
    const body = await response.text()
    throw new ApiError(response.status, body)
  }
}

export async function fetchTasks(
  now: string,
  device: RequestDevice,
  signal?: AbortSignal,
): Promise<TaskResponse[]> {
  const params = new URLSearchParams({ now, device })
  const response = await fetch(`${BASE_URL}/tasks?${params.toString()}`, { signal })
  await ensureOk(response)
  return (await response.json()) as TaskResponse[]
}

export async function createTask(payload: TaskCreate, signal?: AbortSignal): Promise<Task> {
  const response = await fetch(`${BASE_URL}/tasks`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    signal,
  })
  await ensureOk(response)
  return (await response.json()) as Task
}

export async function updateTask(
  id: number,
  payload: TaskUpdate,
  signal?: AbortSignal,
): Promise<Task> {
  const response = await fetch(`${BASE_URL}/tasks/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    signal,
  })
  await ensureOk(response)
  return (await response.json()) as Task
}

export async function deleteTask(id: number, signal?: AbortSignal): Promise<void> {
  const response = await fetch(`${BASE_URL}/tasks/${id}`, { method: 'DELETE', signal })
  await ensureOk(response)
}

/** Returns true iff the error is an AbortError raised by the fetch's `signal`. */
export function isAbortError(err: unknown): boolean {
  return err instanceof DOMException && err.name === 'AbortError'
}
