import client from './client'
import type { Task, TaskCreate, TaskUpdate } from '../types'

export const tasksApi = {
  list: (params?: { date?: string; item_type?: string; status?: string }) =>
    client.get<Task[]>('/tasks', { params }),

  get: (id: number) => client.get<Task>(`/tasks/${id}`),

  create: (data: TaskCreate) => client.post<Task>('/tasks', data),

  update: (id: number, data: TaskUpdate) =>
    client.patch<Task>(`/tasks/${id}`, data),

  delete: (id: number) => client.delete(`/tasks/${id}`),
}
