import React, { useState } from 'react'
import toast from 'react-hot-toast'
import { useScheduleStore } from '../../store/useScheduleStore'
import { tasksApi } from '../../api/tasks'
import type { SlotWithMeta } from '../../types'
import { isoToTimeStr } from '../../utils/dateUtils'

interface Props {
  slot: SlotWithMeta
  onClose: () => void
  onAction: () => void
  onEdit?: (slot: SlotWithMeta) => void
}

export default function SlotDetailPanel({ slot, onClose, onAction, onEdit }: Props) {
  const { lockSlot, unlockSlot } = useScheduleStore()
  const [busy, setBusy] = useState(false)

  async function handleDelete() {
    if (!confirm(`Delete "${slot.title}"?`)) return
    setBusy(true)
    try {
      await tasksApi.delete(slot.ref_id)
      toast.success('Task deleted')
      onAction()
    } catch (e) {
      toast.error(String(e))
    } finally {
      setBusy(false)
    }
  }

  async function handleLock() {
    setBusy(true)
    try {
      if (slot.is_locked) {
        await unlockSlot(slot.slot_id)
        toast.success('Slot unlocked')
      } else {
        await lockSlot(slot.slot_id)
        toast.success('Slot locked')
      }
      onAction()
    } catch (e) {
      toast.error(String(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div
      data-testid="slot-detail-panel"
      className="w-64 bg-white border border-gray-200 rounded-lg shadow-lg p-4 flex flex-col gap-3"
    >
      <div className="flex justify-between items-start">
        <h3 className="font-semibold text-gray-800 truncate">{slot.title}</h3>
        <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-xl leading-none">
          ×
        </button>
      </div>

      <div className="text-sm text-gray-500">
        {isoToTimeStr(slot.start_time)} – {isoToTimeStr(slot.end_time)}
      </div>

      <div className="text-xs text-gray-400 capitalize">
        {slot.slot_type.replace('_', ' ')} · {slot.status}
        {slot.is_locked ? ' · 🔒 Locked' : ''}
        {slot.out_of_category ? ' · ⚠ Out of category' : ''}
      </div>

      <div className="flex flex-col gap-2 mt-2">
        {(slot.slot_type === 'task' || slot.slot_type === 'event') && onEdit && (
          <button
            data-testid="edit-button"
            onClick={() => onEdit(slot)}
            className="px-3 py-1.5 rounded text-sm bg-gray-50 text-gray-700 hover:bg-gray-100"
          >
            Edit
          </button>
        )}
        <button
          data-testid="lock-button"
          onClick={handleLock}
          disabled={busy}
          className="px-3 py-1.5 rounded text-sm bg-blue-50 text-blue-700 hover:bg-blue-100 disabled:opacity-50"
        >
          {slot.is_locked ? 'Unlock' : 'Lock'}
        </button>
        {(slot.slot_type === 'task' || slot.slot_type === 'event') && (
          <button
            data-testid="delete-button"
            onClick={handleDelete}
            disabled={busy}
            className="px-3 py-1.5 rounded text-sm bg-red-50 text-red-700 hover:bg-red-100 disabled:opacity-50"
          >
            Delete
          </button>
        )}
      </div>
    </div>
  )
}
