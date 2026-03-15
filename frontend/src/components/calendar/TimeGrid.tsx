import React, { useRef, useState } from 'react'
import type { SlotWithMeta } from '../../types'
import { minutesFromMidnight } from '../../utils/dateUtils'
import TimeBlock from './TimeBlock'
import { currentDragOffsetMin } from './dragState'

// Grid covers 06:00–23:00 (17 hours = 1020 minutes)
const GRID_START_MIN = 6 * 60   // 360
const GRID_END_MIN   = 23 * 60  // 1380
const GRID_SPAN_MIN  = GRID_END_MIN - GRID_START_MIN
const GRID_HEIGHT    = 680

interface Props {
  slots: SlotWithMeta[]
  onSlotClick: (slot: SlotWithMeta) => void
  /** YYYY-MM-DD – required to enable drag-to-move */
  date?: string
  onSlotMove?: (slotId: number, newStartIso: string) => Promise<unknown>
}

function toPct(startIso: string, endIso: string) {
  const startMin = Math.max(minutesFromMidnight(startIso), GRID_START_MIN)
  const endMin   = Math.min(minutesFromMidnight(endIso),   GRID_END_MIN)
  const topPct    = ((startMin - GRID_START_MIN) / GRID_SPAN_MIN) * 100
  const heightPct = ((endMin - startMin) / GRID_SPAN_MIN) * 100
  return { topPct, heightPct: Math.max(heightPct, 0) }
}

function snapToIso(date: string, rawMin: number): string {
  const snapped = Math.round(rawMin / 15) * 15
  const clamped = Math.max(GRID_START_MIN, Math.min(GRID_END_MIN - 15, snapped))
  const h = Math.floor(clamped / 60)
  const m = clamped % 60
  return `${date}T${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:00`
}

const HOUR_LABELS = Array.from({ length: 17 }, (_, i) => i + 6)

export default function TimeGrid({ slots, onSlotClick, date, onSlotMove }: Props) {
  const gridRef = useRef<HTMLDivElement>(null)
  const [dropLine, setDropLine] = useState<number | null>(null)  // pct 0–100

  function handleDragOver(e: React.DragEvent<HTMLDivElement>) {
    if (!date || !onSlotMove) return
    e.preventDefault()
    e.dataTransfer.dropEffect = 'move'
    // Show snapped drop-line indicator
    const rect = e.currentTarget.getBoundingClientRect()
    const cursorMin = ((e.clientY - rect.top) / GRID_HEIGHT) * GRID_SPAN_MIN + GRID_START_MIN
    const slotTopMin = Math.round((cursorMin - currentDragOffsetMin) / 15) * 15
    const clamped = Math.max(GRID_START_MIN, Math.min(GRID_END_MIN - 15, slotTopMin))
    setDropLine(((clamped - GRID_START_MIN) / GRID_SPAN_MIN) * 100)
  }

  function handleDragLeave() {
    setDropLine(null)
  }

  async function handleDrop(e: React.DragEvent<HTMLDivElement>) {
    setDropLine(null)
    if (!date || !onSlotMove) return
    e.preventDefault()
    const slotId       = Number(e.dataTransfer.getData('slotId'))
    const dragOffsetMin = Number(e.dataTransfer.getData('dragOffsetMin'))
    const rect = e.currentTarget.getBoundingClientRect()
    const dropMin = ((e.clientY - rect.top) / GRID_HEIGHT) * GRID_SPAN_MIN + GRID_START_MIN
    const newStartIso = snapToIso(date, dropMin - dragOffsetMin)
    await onSlotMove(slotId, newStartIso)
  }

  return (
    <div className="relative flex" style={{ height: `${GRID_HEIGHT}px` }}>
      {/* Hour labels */}
      <div className="w-12 flex-shrink-0 relative">
        {HOUR_LABELS.map((h) => {
          const pct = ((h * 60 - GRID_START_MIN) / GRID_SPAN_MIN) * 100
          return (
            <div
              key={h}
              className="absolute text-xs text-gray-400 -translate-y-2"
              style={{ top: `${pct}%` }}
            >
              {h === 12 ? '12pm' : h > 12 ? `${h - 12}pm` : `${h}am`}
            </div>
          )
        })}
      </div>

      {/* Grid lines + slots */}
      <div
        ref={gridRef}
        className="relative flex-1 border-l border-gray-200"
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        {HOUR_LABELS.map((h) => {
          const pct = ((h * 60 - GRID_START_MIN) / GRID_SPAN_MIN) * 100
          return (
            <div
              key={h}
              className="absolute w-full border-t border-gray-100"
              style={{ top: `${pct}%` }}
            />
          )
        })}

        {/* Drop position indicator */}
        {dropLine !== null && (
          <div
            className="absolute w-full border-t-2 border-blue-400 pointer-events-none z-20"
            style={{ top: `${dropLine}%` }}
          />
        )}

        {slots.map((slot) => {
          const { topPct, heightPct } = toPct(slot.start_time, slot.end_time)
          return (
            <TimeBlock
              key={slot.slot_id}
              slot={slot}
              topPct={topPct}
              heightPct={heightPct}
              onClick={onSlotClick}
              draggable={!!onSlotMove}
            />
          )
        })}
      </div>
    </div>
  )
}
