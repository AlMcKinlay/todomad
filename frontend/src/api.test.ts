import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError, createTask, deleteTask, fetchTasks, updateTask } from './api'

function mockResponse(body: unknown, init: ResponseInit = { status: 200 }): Response {
  return new Response(typeof body === 'string' ? body : JSON.stringify(body), {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
}

describe('api.ts', () => {
  let fetchSpy: ReturnType<typeof vi.spyOn>

  beforeEach(() => {
    fetchSpy = vi.spyOn(globalThis, 'fetch')
  })

  afterEach(() => {
    fetchSpy.mockRestore()
  })

  describe('fetchTasks', () => {
    it('builds URL with snake_case query params and parses array', async () => {
      fetchSpy.mockResolvedValueOnce(mockResponse([]))
      const result = await fetchTasks('2026-04-29T14:00:00', 'desktop')
      expect(result).toEqual([])
      const [url] = fetchSpy.mock.calls[0]
      expect(url).toBe('/api/tasks?now=2026-04-29T14%3A00%3A00&device=desktop')
    })

    it('throws ApiError on non-2xx', async () => {
      fetchSpy.mockResolvedValueOnce(mockResponse('bad now', { status: 422 }))
      await expect(fetchTasks('garbage', 'desktop')).rejects.toBeInstanceOf(ApiError)
    })
  })

  describe('createTask', () => {
    it('POSTs JSON body and returns parsed task', async () => {
      const task = { id: 1, title: 'x' }
      fetchSpy.mockResolvedValueOnce(mockResponse(task))
      const result = await createTask({ title: 'x' })
      expect(result).toEqual(task)
      const [url, init] = fetchSpy.mock.calls[0]
      expect(url).toBe('/api/tasks')
      expect(init?.method).toBe('POST')
      expect(init?.headers).toEqual({ 'Content-Type': 'application/json' })
      expect(JSON.parse(init?.body as string)).toEqual({ title: 'x' })
    })

    it('throws on 422 with body included on the error', async () => {
      fetchSpy.mockResolvedValueOnce(mockResponse('title required', { status: 422 }))
      await expect(createTask({ title: '' })).rejects.toMatchObject({
        status: 422,
        body: 'title required',
      })
    })
  })

  describe('updateTask', () => {
    it('PATCHes the task with delta payload', async () => {
      fetchSpy.mockResolvedValueOnce(mockResponse({ id: 1, title: 'renamed' }))
      await updateTask(1, { title: 'renamed' })
      const [url, init] = fetchSpy.mock.calls[0]
      expect(url).toBe('/api/tasks/1')
      expect(init?.method).toBe('PATCH')
      expect(JSON.parse(init?.body as string)).toEqual({ title: 'renamed' })
    })

    it('translates 404 into ApiError', async () => {
      fetchSpy.mockResolvedValueOnce(mockResponse('not found', { status: 404 }))
      await expect(updateTask(99999, { title: 'x' })).rejects.toBeInstanceOf(ApiError)
    })
  })

  describe('deleteTask', () => {
    it('issues DELETE and resolves to void on 204', async () => {
      fetchSpy.mockResolvedValueOnce(new Response(null, { status: 204 }))
      await expect(deleteTask(1)).resolves.toBeUndefined()
      const [url, init] = fetchSpy.mock.calls[0]
      expect(url).toBe('/api/tasks/1')
      expect(init?.method).toBe('DELETE')
    })

    it('throws on non-2xx', async () => {
      fetchSpy.mockResolvedValueOnce(mockResponse('boom', { status: 500 }))
      await expect(deleteTask(1)).rejects.toBeInstanceOf(ApiError)
    })
  })
})
