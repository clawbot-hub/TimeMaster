import client from './client'
import type { Project, ProjectCreate, ProjectDashboard, ProjectUpdate } from '../types'

export const projectsApi = {
  list: (params?: { status?: string }) =>
    client.get<Project[]>('/projects', { params }),

  get: (id: number) => client.get<Project>(`/projects/${id}`),

  create: (data: ProjectCreate) => client.post<Project>('/projects', data),

  update: (id: number, data: ProjectUpdate) =>
    client.patch<Project>(`/projects/${id}`, data),

  delete: (id: number) => client.delete(`/projects/${id}`),

  dashboard: (id: number) =>
    client.get<ProjectDashboard>(`/projects/${id}/dashboard`),
}
