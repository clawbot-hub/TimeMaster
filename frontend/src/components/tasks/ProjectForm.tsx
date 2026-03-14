import React, { useState } from 'react'
import toast from 'react-hot-toast'
import { projectsApi } from '../../api/projects'
import type { ProjectCreate, TimeCategory } from '../../types'

interface Props {
  projectId?: number
  initialValues?: {
    title?: string
    description?: string
    total_hours?: number
    deadline?: string
    daily_budget_minutes?: number
    time_category?: TimeCategory
  }
  onSuccess?: (projectId: number) => void
  onCancel?: () => void
}

export default function ProjectForm({ projectId, initialValues, onSuccess, onCancel }: Props) {
  const isEditMode = projectId !== undefined
  const [title, setTitle] = useState(initialValues?.title ?? '')
  const [description, setDescription] = useState(initialValues?.description ?? '')
  const [totalHours, setTotalHours] = useState(initialValues?.total_hours ?? 10)
  const [deadline, setDeadline] = useState(initialValues?.deadline ?? '')
  const [dailyBudget, setDailyBudget] = useState(initialValues?.daily_budget_minutes ?? 120)
  const [timeCategory, setTimeCategory] = useState<TimeCategory>(initialValues?.time_category ?? 'work')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!title.trim()) { setError('Title is required'); return }
    if (totalHours <= 0) { setError('Total hours must be > 0'); return }
    if (!deadline) { setError('Deadline is required'); return }

    setSubmitting(true)
    setError(null)
    try {
      if (isEditMode) {
        await projectsApi.update(projectId, {
          title: title.trim(),
          description: description || undefined,
          total_hours: totalHours,
          deadline,
          daily_budget_minutes: dailyBudget,
          time_category: timeCategory,
        })
        toast.success('Project updated')
        onSuccess?.(projectId)
      } else {
        const body: ProjectCreate = {
          title: title.trim(),
          description: description || undefined,
          total_hours: totalHours,
          deadline,
          daily_budget_minutes: dailyBudget,
          time_category: timeCategory,
        }
        const res = await projectsApi.create(body)
        toast.success('Project created and scheduled!')
        onSuccess?.(res.data.id)
      }
    } catch (err) {
      setError(String(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-4 max-w-md">
      <h2 className="text-lg font-semibold">{isEditMode ? 'Edit Project' : 'New Project'}</h2>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Title *</label>
        <input
          data-testid="title-input"
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="e.g. Interview Prep"
          className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm
            focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Time category</label>
        <div className="flex gap-2">
          {(['work', 'personal'] as TimeCategory[]).map((c) => (
            <button
              key={c}
              type="button"
              data-testid={`category-${c}`}
              onClick={() => setTimeCategory(c)}
              className={`px-4 py-1.5 rounded-full text-sm font-medium border transition-colors
                ${timeCategory === c
                  ? c === 'work'
                    ? 'bg-blue-600 text-white border-blue-600'
                    : 'bg-green-600 text-white border-green-600'
                  : 'bg-white text-gray-600 border-gray-300 hover:border-gray-400'}`}
            >
              {c.charAt(0).toUpperCase() + c.slice(1)}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Total hours *
          </label>
          <input
            data-testid="total-hours-input"
            type="number"
            min={0.5}
            step={0.5}
            value={totalHours}
            onChange={(e) => setTotalHours(Number(e.target.value))}
            className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm
              focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Daily budget (min)
          </label>
          <input
            data-testid="daily-budget-input"
            type="number"
            min={15}
            step={15}
            value={dailyBudget}
            onChange={(e) => setDailyBudget(Number(e.target.value))}
            className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm
              focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Deadline *</label>
        <input
          data-testid="deadline-input"
          type="date"
          value={deadline}
          onChange={(e) => setDeadline(e.target.value)}
          className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm
            focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Description (optional)
        </label>
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          rows={2}
          className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm
            focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      {error && (
        <div data-testid="form-error" className="text-red-600 text-sm bg-red-50 px-3 py-2 rounded">
          {error}
        </div>
      )}

      <div className="flex gap-3">
        <button
          type="submit"
          data-testid="submit-button"
          disabled={submitting}
          className="px-5 py-2 bg-blue-600 text-white rounded-md text-sm font-medium
            hover:bg-blue-700 disabled:opacity-50"
        >
          {submitting ? 'Saving…' : isEditMode ? 'Save changes' : 'Create project'}
        </button>
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="px-5 py-2 bg-gray-100 text-gray-700 rounded-md text-sm hover:bg-gray-200"
          >
            Cancel
          </button>
        )}
      </div>
    </form>
  )
}
