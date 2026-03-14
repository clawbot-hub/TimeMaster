import React, { useState } from 'react'
import toast from 'react-hot-toast'
import { tasksApi } from '../../api/tasks'
import type { TaskCreate, TimeCategory } from '../../types'

interface Props {
  taskId?: number            // if set → edit mode
  initialValues?: {
    title?: string
    item_type?: 'task' | 'event'
    time_category?: TimeCategory
    duration_minutes?: number
    description?: string
  }
  onSuccess?: (taskId: number, slotDate: string) => void
  onCancel?: () => void
}

const DEFAULT_DURATION = 30

export default function TaskForm({ taskId, initialValues, onSuccess, onCancel }: Props) {
  const [title, setTitle] = useState(initialValues?.title ?? '')
  const [itemType, setItemType] = useState<'task' | 'event'>(initialValues?.item_type ?? 'task')
  const [timeCategory, setTimeCategory] = useState<TimeCategory>(initialValues?.time_category ?? 'work')
  const [duration, setDuration] = useState(initialValues?.duration_minutes ?? DEFAULT_DURATION)
  const [preferredStart, setPreferredStart] = useState('')
  const [description, setDescription] = useState(initialValues?.description ?? '')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const isEditMode = taskId !== undefined

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!title.trim()) {
      setError('Title is required')
      return
    }
    if (duration <= 0) {
      setError('Duration must be > 0')
      return
    }

    setSubmitting(true)
    setError(null)
    try {
      if (isEditMode) {
        await tasksApi.update(taskId, {
          title: title.trim(),
          duration_minutes: duration,
          time_category: timeCategory,
          description: description || undefined,
        })
        toast.success('Task updated')
        onSuccess?.(taskId, '')
      } else {
        const body: TaskCreate = {
          item_type: itemType,
          title: title.trim(),
          duration_minutes: duration,
          time_category: timeCategory,
          description: description || undefined,
          preferred_start: preferredStart ? new Date(preferredStart).toISOString() : undefined,
        }
        const res = await tasksApi.create(body)
        toast.success(`${itemType === 'task' ? 'Task' : 'Event'} scheduled!`)
        onSuccess?.(res.data.id, res.data.slot?.start_time?.slice(0, 10) ?? '')
      }
    } catch (err) {
      setError(String(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-4 max-w-md">
      <h2 className="text-lg font-semibold">
        {isEditMode ? 'Edit Task' : 'New Task / Event'}
      </h2>

      {/* Type selector — only shown in create mode */}
      {!isEditMode && (
        <div className="flex gap-2">
          {(['task', 'event'] as const).map((t) => (
            <button
              key={t}
              type="button"
              data-testid={`item-type-${t}`}
              onClick={() => setItemType(t)}
              className={`px-4 py-1.5 rounded-full text-sm font-medium border transition-colors
                ${itemType === t
                  ? 'bg-blue-600 text-white border-blue-600'
                  : 'bg-white text-gray-600 border-gray-300 hover:border-blue-400'}`}
            >
              {t.charAt(0).toUpperCase() + t.slice(1)}
            </button>
          ))}
        </div>
      )}

      {/* Title */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Title *</label>
        <input
          data-testid="title-input"
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="e.g. Review pull requests"
          className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none
            focus:ring-2 focus:ring-blue-500"
        />
      </div>

      {/* Time category */}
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

      {/* Duration */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Duration (minutes) *
        </label>
        <input
          data-testid="duration-input"
          type="number"
          min={1}
          value={duration}
          onChange={(e) => setDuration(Number(e.target.value))}
          className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none
            focus:ring-2 focus:ring-blue-500"
        />
      </div>

      {/* Preferred start — only in create mode */}
      {!isEditMode && (
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Preferred start (optional)
          </label>
          <input
            data-testid="preferred-start-input"
            type="datetime-local"
            value={preferredStart}
            onChange={(e) => setPreferredStart(e.target.value)}
            className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none
              focus:ring-2 focus:ring-blue-500"
          />
        </div>
      )}

      {/* Description */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Description (optional)
        </label>
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          rows={2}
          className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none
            focus:ring-2 focus:ring-blue-500"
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
          {submitting ? 'Saving…' : isEditMode ? 'Save changes' : 'Add to schedule'}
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
