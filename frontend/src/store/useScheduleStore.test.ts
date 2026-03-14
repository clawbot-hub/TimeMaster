import { describe, it, expect, beforeEach } from 'vitest'
import { useScheduleStore } from './useScheduleStore'
import { act } from '@testing-library/react'

function resetStore() {
  useScheduleStore.setState({
    daySchedule: null,
    weekSchedule: null,
    loading: false,
    error: null,
  })
}

describe('useScheduleStore', () => {
  beforeEach(resetStore)

  it('fetchDay populates daySchedule', async () => {
    await act(() => useScheduleStore.getState().fetchDay('2026-03-14'))
    const state = useScheduleStore.getState()
    expect(state.daySchedule).not.toBeNull()
    expect(state.daySchedule?.date).toBe('2026-03-14')
    expect(state.loading).toBe(false)
  })

  it('fetchWeek populates weekSchedule with 7 days', async () => {
    await act(() => useScheduleStore.getState().fetchWeek())
    const state = useScheduleStore.getState()
    expect(state.weekSchedule?.days).toHaveLength(7)
  })

  it('sets error on failed fetch', async () => {
    const { http, HttpResponse } = await import('msw')
    const { server } = await import('../test/server')
    server.use(
      http.get('/api/v1/schedule/day', () => HttpResponse.json({ detail: 'Error' }, { status: 500 }))
    )
    await act(() => useScheduleStore.getState().fetchDay())
    expect(useScheduleStore.getState().error).not.toBeNull()
  })
})
