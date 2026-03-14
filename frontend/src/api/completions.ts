import client from './client'
import type { CompletionCreate, CompletionResponse, PendingSlot } from '../types'

export const completionsApi = {
  pending: () => client.get<PendingSlot[]>('/completions/pending'),

  create: (data: CompletionCreate) =>
    client.post<CompletionResponse>('/completions', data),

  list: (params?: { date?: string; slot_id?: number }) =>
    client.get<CompletionResponse[]>('/completions', { params }),
}
