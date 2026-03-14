import React, { useEffect, useState } from 'react'
import { useScheduleStore } from '../../store/useScheduleStore'
import type { SlotWithMeta } from '../../types'
import { isoToDayLabel, today } from '../../utils/dateUtils'
import TimeGrid from './TimeGrid'
import SlotDetailPanel from './SlotDetailPanel'
import TaskForm from '../tasks/TaskForm'
import { tasksApi } from '../../api/tasks'

interface Props {
  date?: string
}

export default function DayView({ date }: Props) {
  const { daySchedule, loading, fetchDay, moveSlot } = useScheduleStore()
  const [selectedSlot, setSelectedSlot] = useState<SlotWithMeta | null>(null)
  const [editingSlot, setEditingSlot] = useState<SlotWithMeta | null>(null)
  const [editInitialValues, setEditInitialValues] = useState<{
    title: string
    item_type: 'task' | 'event'
    time_category: 'work' | 'personal'
    duration_minutes: number
    description: string
  } | null>(null)
  const targetDate = date ?? today()

  useEffect(() => {
    fetchDay(targetDate)
  }, [targetDate])

  async function handleEdit(slot: SlotWithMeta) {
    try {
      const res = await tasksApi.get(slot.ref_id)
      const task = res.data
      setEditInitialValues({
        title: task.title,
        item_type: task.item_type as 'task' | 'event',
        time_category: task.time_category as 'work' | 'personal',
        duration_minutes: task.duration_minutes,
        description: task.description ?? '',
      })
      setEditingSlot(slot)
      setSelectedSlot(null)
    } catch {
      // fallback: use slot title only
      setEditInitialValues({
        title: slot.title,
        item_type: slot.slot_type as 'task' | 'event',
        time_category: 'work',
        duration_minutes: 30,
        description: '',
      })
      setEditingSlot(slot)
      setSelectedSlot(null)
    }
  }

  if (loading && !daySchedule) {
    return <div className="p-4 text-gray-500">Loading...</div>
  }

  return (
    <div className="flex gap-4 p-4">
      <div className="flex-1">
        <h2 className="text-lg font-semibold mb-3">
          {daySchedule ? isoToDayLabel(daySchedule.date) : targetDate}
        </h2>
        <TimeGrid
          slots={daySchedule?.slots ?? []}
          onSlotClick={setSelectedSlot}
          date={daySchedule?.date ?? targetDate}
          onSlotMove={moveSlot}
        />
      </div>
      {selectedSlot && !editingSlot && (
        <SlotDetailPanel
          slot={selectedSlot}
          onClose={() => setSelectedSlot(null)}
          onEdit={handleEdit}
          onAction={() => {
            setSelectedSlot(null)
            fetchDay(targetDate)
          }}
        />
      )}
      {editingSlot && editInitialValues && (
        <div className="w-80">
          <TaskForm
            taskId={editingSlot.ref_id}
            initialValues={editInitialValues}
            onSuccess={() => {
              setEditingSlot(null)
              setEditInitialValues(null)
              fetchDay(targetDate)
            }}
            onCancel={() => {
              setEditingSlot(null)
              setEditInitialValues(null)
            }}
          />
        </div>
      )}
    </div>
  )
}
