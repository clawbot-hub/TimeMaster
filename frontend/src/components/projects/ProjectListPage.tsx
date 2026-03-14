import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { projectsApi } from '../../api/projects'
import type { Project, ProjectStatus } from '../../types'

const STATUS_COLORS: Record<ProjectStatus, string> = {
  active: 'bg-blue-100 text-blue-700',
  paused: 'bg-gray-100 text-gray-600',
  at_risk: 'bg-red-100 text-red-700',
  completed: 'bg-green-100 text-green-700',
  archived: 'bg-gray-100 text-gray-400',
}

export default function ProjectListPage() {
  const navigate = useNavigate()
  const [projects, setProjects] = useState<Project[]>([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState<ProjectStatus | 'all'>('all')

  useEffect(() => {
    async function load() {
      try {
        const res = await projectsApi.list(filter !== 'all' ? { status: filter } : {})
        setProjects(res.data)
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [filter])

  if (loading) return <div className="p-4 text-gray-500">Loading…</div>

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-xl font-bold text-gray-800">Projects</h1>
        <button
          onClick={() => navigate('/projects/new')}
          className="px-4 py-1.5 bg-blue-600 text-white rounded-md text-sm hover:bg-blue-700"
        >
          + New Project
        </button>
      </div>

      {/* Status filter */}
      <div className="flex gap-2 mb-6 flex-wrap">
        {(['all', 'active', 'at_risk', 'paused', 'completed', 'archived'] as const).map((s) => (
          <button
            key={s}
            onClick={() => setFilter(s)}
            className={`px-3 py-1 rounded-full text-xs font-medium border transition-colors
              ${filter === s
                ? 'bg-gray-800 text-white border-gray-800'
                : 'bg-white text-gray-600 border-gray-300 hover:border-gray-400'}`}
          >
            {s.charAt(0).toUpperCase() + s.slice(1).replace('_', ' ')}
          </button>
        ))}
      </div>

      {projects.length === 0 && (
        <p className="text-gray-400 text-sm">No projects found.</p>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {projects.map((p) => {
          const totalMin = p.total_hours * 60
          const pct = totalMin > 0 ? Math.min(100, Math.round((p.logged_minutes / totalMin) * 100)) : 0
          const daysLeft = Math.max(0, Math.ceil(
            (new Date(p.deadline).getTime() - Date.now()) / (1000 * 60 * 60 * 24)
          ))

          return (
            <div
              key={p.id}
              onClick={() => navigate(`/projects/${p.id}`)}
              className="bg-white border border-gray-200 rounded-lg p-4 cursor-pointer
                hover:border-blue-300 hover:shadow-sm transition-all"
            >
              {/* Color stripe + title */}
              <div className="flex items-center gap-2 mb-2">
                <div
                  className="w-3 h-3 rounded-full flex-shrink-0"
                  style={{ backgroundColor: p.color_hex }}
                />
                <span className="font-semibold text-gray-800 truncate">{p.title}</span>
              </div>

              {/* Status badge */}
              <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-medium mb-3 ${STATUS_COLORS[p.status]}`}>
                {p.status.replace('_', ' ')}
              </span>

              {/* Progress bar */}
              <div className="h-2 bg-gray-100 rounded-full overflow-hidden mb-1">
                <div
                  className="h-full rounded-full transition-all"
                  style={{ width: `${pct}%`, backgroundColor: p.color_hex }}
                />
              </div>
              <div className="flex justify-between text-xs text-gray-400">
                <span>{pct}% done</span>
                <span>{p.total_hours}h total</span>
              </div>

              {/* Deadline */}
              <div className="mt-2 text-xs text-gray-400">
                Deadline: <span className={daysLeft <= 3 ? 'text-red-500 font-medium' : ''}>
                  {p.deadline} ({daysLeft}d left)
                </span>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
