import React, { useEffect, useState } from 'react'
import { addDays, format, subDays } from 'date-fns'
import toast from 'react-hot-toast'
import { useScheduleStore } from '../../store/useScheduleStore'
import { scheduleApi } from '../../api/schedule'
import { tasksApi } from '../../api/tasks'
import { currentWeekStart, minutesFromMidnight, toDateStr } from '../../utils/dateUtils'
import { currentDragOffsetMin } from './dragState'
import type { SlotWithMeta } from '../../types'
import TimeBlock from './TimeBlock'
import SlotDetailPanel from './SlotDetailPanel'
import TaskForm from '../tasks/TaskForm'

const DAY_LABELS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']

// Grid covers 06:00–23:00 (same as DayView's TimeGrid)
const GRID_START_MIN = 6 * 60
const GRID_END_MIN = 23 * 60
const GRID_SPAN_MIN = GRID_END_MIN - GRID_START_MIN
const HOUR_LABELS = Array.from({ length: 17 }, (_, i) => i + 6)
const GRID_HEIGHT = 680


function toPct(min: number) {
  return ((min - GRID_START_MIN) / GRID_SPAN_MIN) * 100
}

function slotPcts(slot: SlotWithMeta) {
  const startMin = Math.max(minutesFromMidnight(slot.start_time), GRID_START_MIN)
  const endMin = Math.min(minutesFromMidnight(slot.end_time), GRID_END_MIN)
  const topPct = ((startMin - GRID_START_MIN) / GRID_SPAN_MIN) * 100
  const heightPct = Math.max(((endMin - startMin) / GRID_SPAN_MIN) * 100, 0)
  return { topPct, heightPct }
}

interface Props {
  weekStart?: string
}

function snapToIso(date: string, rawMin: number): string {
  const snapped = Math.round(rawMin / 15) * 15
  const clamped = Math.max(GRID_START_MIN, Math.min(GRID_END_MIN - 15, snapped))
  const h = Math.floor(clamped / 60)
  const m = clamped % 60
  return `${date}T${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:00`
}

export default function WeekView({ weekStart }: Props) {
  const { weekSchedule, loading, fetchWeek } = useScheduleStore()
  const startStr = weekStart ?? currentWeekStart()

  const [selectedSlot, setSelectedSlot] = useState<SlotWithMeta | null>(null)
  const [editingSlot, setEditingSlot] = useState<SlotWithMeta | null>(null)
  const [editInitialValues, setEditInitialValues] = useState<{
    title: string
    item_type: 'task' | 'event'
    time_category: 'work' | 'personal'
    duration_minutes: number
    description: string
  } | null>(null)

  // dropLine: { col, pct } — shows slot-top position while dragging
  const [dropLine, setDropLine] = useState<{ col: number; pct: number } | null>(null)

  useEffect(() => {
    fetchWeek(startStr)
  }, [startStr])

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
    } catch {
      setEditInitialValues({
        title: slot.title,
        item_type: slot.slot_type as 'task' | 'event',
        time_category: 'personal',
        duration_minutes: 30,
        description: '',
      })
    }
    setEditingSlot(slot)
    setSelectedSlot(null)
  }

  function handleColumnDragOver(e: React.DragEvent<HTMLDivElement>, colIndex: number) {
    e.preventDefault()
    e.dataTransfer.dropEffect = 'move'
    const rect = e.currentTarget.getBoundingClientRect()
    const cursorMin = ((e.clientY - rect.top) / GRID_HEIGHT) * GRID_SPAN_MIN + GRID_START_MIN
    // Show where the slot TOP will land (cursor position minus grab offset), snapped to 15min
    const slotTopMin = Math.round((cursorMin - currentDragOffsetMin) / 15) * 15
    const clamped = Math.max(GRID_START_MIN, Math.min(GRID_END_MIN - 15, slotTopMin))
    setDropLine({ col: colIndex, pct: ((clamped - GRID_START_MIN) / GRID_SPAN_MIN) * 100 })
  }

  async function handleColumnDrop(e: React.DragEvent<HTMLDivElement>, dateStr: string) {
    setDropLine(null)
    e.preventDefault()
    const slotId        = Number(e.dataTransfer.getData('slotId'))
    const dragOffsetMin = Number(e.dataTransfer.getData('dragOffsetMin'))
    const rect = e.currentTarget.getBoundingClientRect()
    const dropMin = ((e.clientY - rect.top) / GRID_HEIGHT) * GRID_SPAN_MIN + GRID_START_MIN
    const newStartIso = snapToIso(dateStr, dropMin - dragOffsetMin)
    try {
      await scheduleApi.moveSlot(slotId, newStartIso)
      toast.success('Moved')
      fetchWeek(weekSchedule?.week_start ?? startStr)
    } catch (err) {
      toast.error(String(err))
    }
  }

  function navigate(delta: number) {
    const base = new Date((weekSchedule?.week_start ?? startStr) + 'T00:00:00')
    const next = delta > 0 ? addDays(base, 7) : subDays(base, 7)
    fetchWeek(toDateStr(next))
  }

  if (loading && !weekSchedule) {
    return <div className="p-4 text-gray-500">Loading…</div>
  }

  const days = weekSchedule?.days ?? Array.from({ length: 7 }, () => null)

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
        <span data-testid="week-range" className="font-semibold text-gray-700">
          {weekSchedule
            ? format(new Date(weekSchedule.week_start + 'T00:00:00'), 'MMM d')
            : startStr}{' '}
          –{' '}
          {weekSchedule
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

      <div className="flex gap-4">
        {/* Time grid */}
        <div className="flex overflow-x-auto flex-1">
          {/* Hour label column */}
          <div className="w-12 flex-shrink-0 flex flex-col">
            {/* Invisible spacer matching the day header height */}
            <div className="bg-gray-50 px-1 py-1 text-center border-b border-gray-200 invisible">
              <div className="text-xs font-semibold">X</div>
              <div className="text-sm font-bold">X</div>
            </div>
            <div className="relative" style={{ height: `${GRID_HEIGHT}px` }}>
              {HOUR_LABELS.map((h) => (
                <div
                  key={h}
                  className="absolute text-xs text-gray-400 -translate-y-2 text-right pr-1 w-full"
                  style={{ top: `${toPct(h * 60)}%` }}
                >
                  {h === 12 ? '12pm' : h > 12 ? `${h - 12}pm` : `${h}am`}
                </div>
              ))}
            </div>
          </div>

          {/* 7 day columns */}
          <div className="flex flex-1 gap-px" data-testid="week-grid">
            {days.map((day, i) => {
              const dateStr = day?.date ?? ''

              return (
                <div
                  key={i}
                  data-testid="week-day-column"
                  className="flex-1 min-w-0 border border-gray-200 rounded-lg overflow-hidden"
                >
                  {/* Day header */}
                  <div className="bg-gray-50 px-1 py-1 text-center border-b border-gray-200 sticky top-0 z-10">
                    <div className="text-xs font-semibold text-gray-500">{DAY_LABELS[i]}</div>
                    {dateStr && (
                      <div className="text-sm font-bold text-gray-800">
                        {format(new Date(dateStr + 'T00:00:00'), 'd')}
                      </div>
                    )}
                  </div>

                  {/* Time grid for this day */}
                  <div
                    className="relative border-l border-gray-100"
                    style={{ height: `${GRID_HEIGHT}px` }}
                    onDragOver={dateStr ? (e) => handleColumnDragOver(e, i) : undefined}
                    onDragLeave={() => setDropLine(null)}
                    onDrop={dateStr ? (e) => handleColumnDrop(e, dateStr) : undefined}
                  >
                    {/* Hour lines */}
                    {HOUR_LABELS.map((h) => (
                      <div
                        key={h}
                        className="absolute w-full border-t border-gray-100"
                        style={{ top: `${toPct(h * 60)}%` }}
                      />
                    ))}

                    {/* Drop position indicator (shows slot top) */}
                    {dropLine?.col === i && (
                      <div
                        className="absolute w-full border-t-2 border-blue-400 pointer-events-none z-20"
                        style={{ top: `${dropLine.pct}%` }}
                      />
                    )}

                    {/* Slot cards */}
                    {day?.slots.map((slot) => {
                      const { topPct, heightPct } = slotPcts(slot)
                      return (
                        <TimeBlock
                          key={slot.slot_id}
                          slot={slot}
                          topPct={topPct}
                          heightPct={heightPct}
                          onClick={(s) => {
                            setEditingSlot(null)
                            setEditInitialValues(null)
                            setSelectedSlot(s)
                          }}
                          draggable
                        />
                      )
                    })}
                  </div>
                </div>
              )
            })}
          </div>
        </div>

        {/* Side panel: slot detail or edit form */}
        {selectedSlot && !editingSlot && (
          <SlotDetailPanel
            slot={selectedSlot}
            onClose={() => setSelectedSlot(null)}
            onEdit={handleEdit}
            onAction={() => {
              setSelectedSlot(null)
              fetchWeek(weekSchedule?.week_start ?? startStr)
            }}
          />
        )}
        {editingSlot && editInitialValues && (
          <div className="w-80 flex-shrink-0">
            <TaskForm
              taskId={editingSlot.ref_id}
              initialValues={editInitialValues}
              onSuccess={() => {
                setEditingSlot(null)
                setEditInitialValues(null)
                fetchWeek(weekSchedule?.week_start ?? startStr)
              }}
              onCancel={() => {
                setEditingSlot(null)
                setEditInitialValues(null)
              }}
            />
          </div>
        )}
      </div>
    </div>
  )
}

