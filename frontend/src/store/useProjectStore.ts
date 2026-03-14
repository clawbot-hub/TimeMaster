import { create } from 'zustand'
import { projectsApi } from '../api/projects'
import type { Project, ProjectCreate, ProjectDashboard, ProjectUpdate } from '../types'

interface ProjectState {
  projects: Project[]
  dashboard: ProjectDashboard | null
  loading: boolean
  error: string | null

  fetchProjects: (status?: string) => Promise<void>
  fetchDashboard: (id: number) => Promise<void>
  createProject: (data: ProjectCreate) => Promise<Project>
  updateProject: (id: number, data: ProjectUpdate) => Promise<Project>
  deleteProject: (id: number) => Promise<void>
}

export const useProjectStore = create<ProjectState>((set, get) => ({
  projects: [],
  dashboard: null,
  loading: false,
  error: null,

  fetchProjects: async (status) => {
    set({ loading: true, error: null })
    try {
      const res = await projectsApi.list(status ? { status } : {})
      set({ projects: res.data, loading: false })
    } catch (err) {
      set({ error: String(err), loading: false })
    }
  },

  fetchDashboard: async (id) => {
    set({ loading: true, error: null })
    try {
      const res = await projectsApi.dashboard(id)
      set({ dashboard: res.data, loading: false })
    } catch (err) {
      set({ error: String(err), loading: false })
    }
  },

  createProject: async (data) => {
    const res = await projectsApi.create(data)
    set((state) => ({ projects: [...state.projects, res.data] }))
    return res.data
  },

  updateProject: async (id, data) => {
    const res = await projectsApi.update(id, data)
    set((state) => ({
      projects: state.projects.map((p) => (p.id === id ? res.data : p)),
    }))
    return res.data
  },

  deleteProject: async (id) => {
    await projectsApi.delete(id)
    set((state) => ({
      projects: state.projects.filter((p) => p.id !== id),
    }))
  },
}))
