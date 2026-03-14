import { create } from 'zustand'
import { completionsApi } from '../api/completions'
import type { CompletionCreate, CompletionResponse, PendingSlot } from '../types'

interface CompletionState {
  pending: PendingSlot[]
  loading: boolean
  error: string | null

  fetchPending: () => Promise<void>
  submitCompletion: (data: CompletionCreate) => Promise<CompletionResponse>
}

export const useCompletionStore = create<CompletionState>((set, get) => ({
  pending: [],
  loading: false,
  error: null,

  fetchPending: async () => {
    set({ loading: true, error: null })
    try {
      const res = await completionsApi.pending()
      set({ pending: res.data, loading: false })
    } catch (err) {
      set({ error: String(err), loading: false })
    }
  },

  submitCompletion: async (data) => {
    const res = await completionsApi.create(data)
    // Remove from pending list
    set((state) => ({
      pending: state.pending.filter((p) => p.slot_id !== data.slot_id),
    }))
    return res.data
  },
}))
