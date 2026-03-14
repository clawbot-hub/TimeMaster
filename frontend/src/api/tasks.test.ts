import { describe, it, expect } from 'vitest'
import { tasksApi } from './tasks'

describe('tasksApi', () => {
  it('list returns array', async () => {
    const res = await tasksApi.list()
    expect(Array.isArray(res.data)).toBe(true)
  })

  it('create sends correct body and returns task with slot', async () => {
    const res = await tasksApi.create({
      item_type: 'task',
      title: 'Test',
      duration_minutes: 30,
      time_category: 'work',
    })
    expect(res.data.id).toBe(99)
    expect(res.data.slot).not.toBeNull()
  })

  it('throws on error response', async () => {
    const { http, HttpResponse } = await import('msw')
    const { server } = await import('../test/server')
    server.use(
      http.post('/api/v1/tasks', () => HttpResponse.json({ detail: 'Conflict' }, { status: 409 }))
    )
    await expect(tasksApi.create({
      item_type: 'task', title: 'T', duration_minutes: 30, time_category: 'work',
    })).rejects.toThrow()
  })
})
