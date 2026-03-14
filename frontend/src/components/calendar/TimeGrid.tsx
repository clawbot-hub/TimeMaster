import React from 'react'
import type { SlotWithMeta } from '../../types'
import { minutesFromMidnight } from '../../utils/dateUtils'
import TimeBlock from './TimeBlock'

// Grid covers 06:00–23:00 (17 hours = 1020 minutes)
const GRID_START_MIN = 6 * 60   // 360
const GRID_END_MIN   = 23 * 60  // 1380
const GRID_SPAN_MIN  = GRID_END_MIN - GRID_START_MIN

interface Props {
  slots: SlotWithMeta[]
  onSlotClick: (slot: SlotWithMeta) => void
}

function toPct(startIso: string, endIso: string) {
  const startMin = Math.max(minutesFromMidnight(startIso), GRID_START_MIN)
  const endMin   = Math.min(minutesFromMidnight(endIso),   GRID_END_MIN)
  const topPct    = ((startMin - GRID_START_MIN) / GRID_SPAN_MIN) * 100
  const heightPct = ((endMin - startMin) / GRID_SPAN_MIN) * 100
  return { topPct, heightPct: Math.max(heightPct, 0) }
}

const HOUR_LABELS = Array.from({ length: 17 }, (_, i) => i + 6)

export default function TimeGrid({ slots, onSlotClick }: Props) {
  return (
    <div className="relative flex" style={{ height: '680px' }}>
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
      <div className="relative flex-1 border-l border-gray-200">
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

        {slots.map((slot) => {
          const { topPct, heightPct } = toPct(slot.start_time, slot.end_time)
          return (
            <TimeBlock
              key={slot.slot_id}
              slot={slot}
              topPct={topPct}
              heightPct={heightPct}
              onClick={onSlotClick}
            />
          )
        })}
      </div>
    </div>
  )
}
