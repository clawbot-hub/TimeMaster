import React, { useEffect, useState } from 'react'
import { useScheduleStore } from '../../store/useScheduleStore'
import type { SlotWithMeta } from '../../types'
import { isoToDayLabel, today } from '../../utils/dateUtils'
import TimeGrid from './TimeGrid'
import SlotDetailPanel from './SlotDetailPanel'

interface Props {
  date?: string
}

export default function DayView({ date }: Props) {
  const { daySchedule, loading, fetchDay } = useScheduleStore()
  const [selectedSlot, setSelectedSlot] = useState<SlotWithMeta | null>(null)
  const targetDate = date ?? today()

  useEffect(() => {
    fetchDay(targetDate)
  }, [targetDate])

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
        />
      </div>
      {selectedSlot && (
        <SlotDetailPanel
          slot={selectedSlot}
          onClose={() => setSelectedSlot(null)}
          onAction={() => {
            setSelectedSlot(null)
            fetchDay(targetDate)
          }}
        />
      )}
    </div>
  )
}
