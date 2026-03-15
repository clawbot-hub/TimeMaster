import React from 'react'
import type { SlotWithMeta } from '../../types'
import { isoToTimeStr } from '../../utils/dateUtils'
import { setDragOffsetMin } from './dragState'

// Must match TimeGrid/WeekView constants
const GRID_SPAN_MIN = 1020  // 6am–11pm
const GRID_HEIGHT   = 680

interface Props {
  slot: SlotWithMeta
  topPct: number     // 0–100 within the grid
  heightPct: number  // 0–100 within the grid
  onClick: (slot: SlotWithMeta) => void
  draggable?: boolean
}

const STATUS_OPACITY: Record<string, string> = {
  scheduled:  'opacity-100',
  completed:  'opacity-50',
  incomplete: 'opacity-60',
}

export default function TimeBlock({ slot, topPct, heightPct, onClick, draggable }: Props) {
  const opacity = STATUS_OPACITY[slot.status] ?? 'opacity-100'
  const bg = slot.color_hex ?? '#4A90E2'
  // Only scheduled, unlocked slots are draggable
  const canDrag = draggable && !slot.is_locked && slot.status === 'scheduled'

  function handleDragStart(e: React.DragEvent<HTMLDivElement>) {
    // Store the cursor's offset (in minutes) from the slot's top edge.
    // This lets the drop target preserve the grab position when placing the slot.
    const rect = e.currentTarget.getBoundingClientRect()
    const dragOffsetMin = (e.clientY - rect.top) * (GRID_SPAN_MIN / GRID_HEIGHT)
    setDragOffsetMin(dragOffsetMin)
    e.dataTransfer.setData('slotId', String(slot.slot_id))
    e.dataTransfer.setData('dragOffsetMin', String(dragOffsetMin))
    e.dataTransfer.effectAllowed = 'move'
  }

  return (
    <div
      role="button"
      tabIndex={0}
      data-testid="time-block"
      data-slot-id={slot.slot_id}
      draggable={canDrag}
      className={`absolute left-0 right-1 rounded px-1 py-0.5 select-none
        text-white text-xs overflow-hidden ${opacity}
        ${canDrag ? 'cursor-grab active:cursor-grabbing' : 'cursor-pointer'}`}
      style={{
        top: `${topPct}%`,
        height: `${heightPct}%`,
        backgroundColor: bg,
        minHeight: '18px',
        border: slot.is_locked ? '2px solid white' : 'none',
      }}
      onClick={() => onClick(slot)}
      onKeyDown={(e) => e.key === 'Enter' && onClick(slot)}
      onDragStart={canDrag ? handleDragStart : undefined}
    >
      <div className="font-semibold truncate">{slot.title}</div>
      <div className="opacity-80 truncate">{isoToTimeStr(slot.start_time)}</div>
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
