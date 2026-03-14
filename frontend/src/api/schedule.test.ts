import { describe, it, expect } from 'vitest'
import { scheduleApi } from './schedule'

describe('scheduleApi', () => {
  it('getDay calls /schedule/day', async () => {
    const res = await scheduleApi.getDay('2026-03-14')
    expect(res.data.date).toBe('2026-03-14')
    expect(Array.isArray(res.data.slots)).toBe(true)
  })

  it('getWeek calls /schedule/week', async () => {
    const res = await scheduleApi.getWeek()
    expect(res.data.days).toHaveLength(7)
  })

  it('lockSlot returns is_locked=1', async () => {
    const res = await scheduleApi.lockSlot(1)
    expect(res.data.is_locked).toBe(1)
  })

  it('unlockSlot returns is_locked=0', async () => {
    const res = await scheduleApi.unlockSlot(1)
    expect(res.data.is_locked).toBe(0)
  })

  it('skipSlot returns status=skipped', async () => {
    const res = await scheduleApi.skipSlot(1)
    expect(res.data.status).toBe('skipped')
  })

  it('reschedule returns rescheduled_count', async () => {
    const res = await scheduleApi.reschedule()
    expect(res.data.rescheduled_count).toBeDefined()
  })
})
