import { create } from 'zustand'
import { availabilityApi } from '../api/availability'
import type { AvailabilityBlock, AvailabilityCreate } from '../types'

interface AvailState {
  blocks: AvailabilityBlock[]
  loading: boolean
  error: string | null

  fetchBlocks: (windowType?: string) => Promise<void>
  createBlock: (data: AvailabilityCreate) => Promise<AvailabilityBlock>
  deleteBlock: (id: number) => Promise<void>
}

export const useAvailStore = create<AvailState>((set) => ({
  blocks: [],
  loading: false,
  error: null,

  fetchBlocks: async (windowType) => {
    set({ loading: true, error: null })
    try {
      const res = await availabilityApi.list(windowType ? { window_type: windowType } : {})
      set({ blocks: res.data, loading: false })
    } catch (err) {
      set({ error: String(err), loading: false })
    }
  },

  createBlock: async (data) => {
    const res = await availabilityApi.create(data)
    set((state) => ({ blocks: [...state.blocks, res.data] }))
    return res.data
  },

  deleteBlock: async (id) => {
    await availabilityApi.delete(id)
    set((state) => ({ blocks: state.blocks.filter((b) => b.id !== id) }))
  },
}))
