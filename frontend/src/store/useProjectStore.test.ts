import { describe, it, expect, beforeEach } from 'vitest'
import { useProjectStore } from './useProjectStore'
import { act } from '@testing-library/react'

function resetStore() {
  useProjectStore.setState({ projects: [], dashboard: null, loading: false, error: null })
}

describe('useProjectStore', () => {
  beforeEach(resetStore)

  it('fetchProjects populates projects', async () => {
    await act(() => useProjectStore.getState().fetchProjects())
    expect(useProjectStore.getState().projects.length).toBeGreaterThan(0)
  })

  it('fetchDashboard maps response correctly', async () => {
    await act(() => useProjectStore.getState().fetchDashboard(1))
    const { dashboard } = useProjectStore.getState()
    expect(dashboard).not.toBeNull()
    expect(dashboard?.progress_pct).toBe(35.0)
    expect(dashboard?.on_track).toBe(true)
    expect(dashboard?.blocks_scheduled).toBe(6)
    expect(dashboard?.blocks_completed).toBe(2)
  })

  it('createProject adds to list', async () => {
    await act(() =>
      useProjectStore.getState().createProject({
        title: 'New Proj',
        total_hours: 5,
        deadline: '2026-05-01',
        daily_budget_minutes: 60,
        time_category: 'work',
      })
    )
    expect(useProjectStore.getState().projects.length).toBeGreaterThan(0)
  })
})
