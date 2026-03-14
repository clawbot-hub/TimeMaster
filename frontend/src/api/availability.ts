import client from './client'
import type { AvailabilityBlock, AvailabilityCreate } from '../types'

export const availabilityApi = {
  list: (params?: { window_type?: string }) =>
    client.get<AvailabilityBlock[]>('/availability', { params }),

  create: (data: AvailabilityCreate) =>
    client.post<AvailabilityBlock>('/availability', data),

  update: (id: number, data: Partial<AvailabilityCreate>) =>
    client.put<AvailabilityBlock>(`/availability/${id}`, data),

  delete: (id: number) => client.delete(`/availability/${id}`),

  seedDefaults: () => client.post('/availability/seed-defaults'),
}
