import React from 'react'
import type { SlotWithMeta } from '../../types'
import { isoToTimeStr, durationMinutes } from '../../utils/dateUtils'

interface Props {
  slot: SlotWithMeta
  topPct: number     // 0–100 within the grid
  heightPct: number  // 0–100 within the grid
  onClick: (slot: SlotWithMeta) => void
}

const STATUS_OPACITY: Record<string, string> = {
  scheduled: 'opacity-100',
  completed: 'opacity-50',
  incomplete: 'opacity-60',
  skipped: 'opacity-30',
}

export default function TimeBlock({ slot, topPct, heightPct, onClick }: Props) {
  const opacity = STATUS_OPACITY[slot.status] ?? 'opacity-100'
  const bg = slot.color_hex ?? '#4A90E2'

  return (
    <div
      role="button"
      tabIndex={0}
      data-testid="time-block"
      data-slot-id={slot.slot_id}
      className={`absolute left-0 right-1 rounded px-1 py-0.5 cursor-pointer select-none
        text-white text-xs overflow-hidden ${opacity}`}
      style={{
        top: `${topPct}%`,
        height: `${heightPct}%`,
        backgroundColor: bg,
        minHeight: '18px',
        border: slot.is_locked ? '2px solid white' : 'none',
      }}
      onClick={() => onClick(slot)}
      onKeyDown={(e) => e.key === 'Enter' && onClick(slot)}
    >
      <div className="font-semibold truncate">{slot.title}</div>
      <div className="opacity-80 truncate">
        {isoToTimeStr(slot.start_time)}
      </div>
      {slot.out_of_category === 1 && (
        <span
          data-testid="out-of-category-badge"
          className="absolute top-0.5 right-0.5 bg-yellow-400 text-yellow-900
            text-[9px] px-0.5 rounded"
        >
          !
        </span>
      )}
    </div>
  )
}
