import client from './client'
import type { SubscribeRequest, SubscribeResponse } from '../types'

export const notificationsApi = {
  subscribe: (data: SubscribeRequest) =>
    client.post<SubscribeResponse>('/notifications/subscribe', data),

  unsubscribe: (endpoint: string) =>
    client.delete('/notifications/subscribe', { params: { endpoint } }),

  getVapidKey: () =>
    client.get<{ public_key: string }>('/notifications/vapid-public-key'),

  sendTest: (title?: string, body?: string) =>
    client.post<{ sent: number }>('/notifications/test', { title, body }),

  getLogs: () => client.get('/notifications/logs'),
}
