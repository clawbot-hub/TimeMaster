import React, { useEffect } from 'react'
import { addDays, format, subDays } from 'date-fns'
import { useScheduleStore } from '../../store/useScheduleStore'
import { currentWeekStart, getMondayOf, toDateStr } from '../../utils/dateUtils'

const DAY_LABELS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

interface Props {
  weekStart?: string
  onDayClick?: (date: string) => void
}

export default function WeekView({ weekStart, onDayClick }: Props) {
  const { weekSchedule, loading, fetchWeek } = useScheduleStore()
  const startStr = weekStart ?? currentWeekStart()

  useEffect(() => {
    fetchWeek(startStr)
  }, [startStr])

  function navigate(delta: number) {
    const base = new Date(startStr + 'T00:00:00')
    const next = delta > 0 ? addDays(base, 7) : subDays(base, 7)
    fetchWeek(toDateStr(next))
  }

  if (loading && !weekSchedule) {
    return <div className="p-4 text-gray-500">Loading...</div>
  }

  return (
    <div className="p-4">
      {/* Navigation */}
      <div className="flex items-center gap-4 mb-4">
        <button
          data-testid="prev-week"
          onClick={() => navigate(-1)}
          className="px-3 py-1 rounded bg-gray-100 hover:bg-gray-200 text-sm"
        >
          ← Prev
        </button>
        <span className="font-semibold text-gray-700">
          {weekSchedule
            ? format(new Date(weekSchedule.week_start + 'T00:00:00'), 'MMM d')
            : startStr}{' '}
          – {weekSchedule
            ? format(addDays(new Date(weekSchedule.week_start + 'T00:00:00'), 6), 'MMM d, yyyy')
            : ''}
        </span>
        <button
          data-testid="next-week"
          onClick={() => navigate(1)}
          className="px-3 py-1 rounded bg-gray-100 hover:bg-gray-200 text-sm"
        >
          Next →
        </button>
      </div>

      {/* 7-column grid */}
      <div className="grid grid-cols-7 gap-1" data-testid="week-grid">
        {(weekSchedule?.days ?? Array.from({ length: 7 }, () => null)).map(
          (day, i) => {
            const dateStr = day?.date ?? ''
            const totalMin = day?.slots.reduce((sum, s) => {
              const ms = new Date(s.end_time).getTime() - new Date(s.start_time).getTime()
              return sum + ms / 60000
            }, 0) ?? 0

            return (
              <div
                key={i}
                data-testid="week-day-column"
                className="border border-gray-200 rounded-lg overflow-hidden cursor-pointer
                  hover:border-blue-300 transition-colors"
                onClick={() => dateStr && onDayClick?.(dateStr)}
              >
                {/* Header */}
                <div className="bg-gray-50 px-2 py-1 text-center border-b border-gray-200">
                  <div className="text-xs font-semibold text-gray-500">{DAY_LABELS[i]}</div>
                  {dateStr && (
                    <div className="text-sm font-bold text-gray-800">
                      {format(new Date(dateStr + 'T00:00:00'), 'd')}
                    </div>
                  )}
                  {totalMin > 0 && (
                    <div className="text-[10px] text-gray-400">{totalMin}m</div>
                  )}
                </div>

                {/* Slots */}
                <div className="p-1 flex flex-col gap-0.5 min-h-16">
                  {day?.slots.map((slot) => (
                    <div
                      key={slot.slot_id}
                      className="text-[10px] px-1 py-0.5 rounded text-white truncate"
                      style={{ backgroundColor: slot.color_hex }}
                    >
                      {slot.title}
                    </div>
                  ))}
                </div>
              </div>
            )
          }
        )}
      </div>
    </div>
  )
}
