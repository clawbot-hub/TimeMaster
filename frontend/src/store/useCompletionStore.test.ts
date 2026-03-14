import { describe, it, expect, beforeEach } from 'vitest'
import { useCompletionStore } from './useCompletionStore'
import { act } from '@testing-library/react'

function resetStore() {
  useCompletionStore.setState({ pending: [], loading: false, error: null })
}

describe('useCompletionStore', () => {
  beforeEach(resetStore)

  it('fetchPending populates pending list', async () => {
    await act(() => useCompletionStore.getState().fetchPending())
    expect(useCompletionStore.getState().pending.length).toBeGreaterThan(0)
  })

  it('submitCompletion removes from pending', async () => {
    await act(() => useCompletionStore.getState().fetchPending())
    const initial = useCompletionStore.getState().pending.length
    await act(() =>
      useCompletionStore.getState().submitCompletion({ slot_id: 5, status: 'completed' })
    )
    expect(useCompletionStore.getState().pending.length).toBe(initial - 1)
  })

  it('submitCompletion returns completion response', async () => {
    await act(() => useCompletionStore.getState().fetchPending())
    let result: unknown
    await act(async () => {
      result = await useCompletionStore.getState().submitCompletion({ slot_id: 5, status: 'completed' })
    })
    expect((result as Record<string, unknown>).status).toBe('completed')
  })
})
