import React, { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { useCompletionStore } from '../../store/useCompletionStore'
import type { CompletionStatus, PendingSlot } from '../../types'
import { isoToTimeStr } from '../../utils/dateUtils'

interface SlotEntry {
  slot: PendingSlot
  status: CompletionStatus
  progressPct: number
  remainingMinutes: number
  notes: string
}

export default function EndOfDayPage() {
  const { pending, loading, fetchPending, submitCompletion } = useCompletionStore()
  const [entries, setEntries] = useState<SlotEntry[]>([])
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    fetchPending()
  }, [])

  useEffect(() => {
    setEntries(
      pending.map((slot) => ({
        slot,
        status: 'completed',
        progressPct: 100,
        remainingMinutes: 0,
        notes: '',
      }))
    )
  }, [pending])

  function updateEntry(slotId: number, patch: Partial<SlotEntry>) {
    setEntries((prev) =>
      prev.map((e) => (e.slot.slot_id === slotId ? { ...e, ...patch } : e))
    )
  }

  async function handleSubmitAll() {
    setSubmitting(true)
    try {
      for (const entry of entries) {
        await submitCompletion({
          slot_id: entry.slot.slot_id,
          status: entry.status,
          progress_pct: entry.status !== 'completed' ? entry.progressPct : undefined,
          remaining_minutes: entry.status === 'partial' ? entry.remainingMinutes : undefined,
          notes: entry.notes || undefined,
        })
      }
      toast.success('All completions recorded!')
    } catch (err) {
      toast.error(String(err))
    } finally {
      setSubmitting(false)
    }
  }

  if (loading && pending.length === 0) {
    return <div className="p-4 text-gray-500">Loading…</div>
  }

  if (entries.length === 0) {
    return (
      <div className="p-8 text-center text-gray-500">
        <p className="text-lg">No pending completions</p>
        <p className="text-sm mt-1">You're all caught up!</p>
      </div>
    )
  }

  return (
    <div className="p-4 max-w-2xl mx-auto" data-testid="end-of-day-page">
      <h1 className="text-xl font-bold text-gray-800 mb-4">End of Day Review</h1>
      <p className="text-sm text-gray-500 mb-6">
        {entries.length} slot{entries.length !== 1 ? 's' : ''} need your review
      </p>

      <div className="flex flex-col gap-4">
        {entries.map((entry) => (
          <div
            key={entry.slot.slot_id}
            data-testid="pending-slot-card"
            className="border border-gray-200 rounded-lg p-4"
          >
            <div className="flex justify-between items-start mb-3">
              <div>
                <div className="font-semibold text-gray-800">{entry.slot.title}</div>
                <div className="text-xs text-gray-400 mt-0.5">
                  {isoToTimeStr(entry.slot.start_time)} – {isoToTimeStr(entry.slot.end_time)}
                </div>
              </div>
            </div>

            {/* Status selector */}
            <div className="flex gap-2 mb-3">
              {(['completed', 'partial', 'incomplete'] as CompletionStatus[]).map((s) => (
                <button
                  key={s}
                  data-testid={`status-${s}`}
                  type="button"
                  onClick={() => updateEntry(entry.slot.slot_id, { status: s })}
                  className={`px-3 py-1 rounded-full text-xs font-medium border transition-colors
                    ${entry.status === s
                      ? s === 'completed'
                        ? 'bg-green-600 text-white border-green-600'
                        : s === 'partial'
                          ? 'bg-yellow-500 text-white border-yellow-500'
                          : 'bg-red-500 text-white border-red-500'
                      : 'bg-white text-gray-600 border-gray-300 hover:border-gray-400'}`}
                >
                  {s.charAt(0).toUpperCase() + s.slice(1)}
                </button>
              ))}
            </div>

            {/* Partial fields */}
            {entry.status === 'partial' && (
              <div className="grid grid-cols-2 gap-3 mb-3">
                <div>
                  <label className="block text-xs text-gray-500 mb-1">Progress %</label>
                  <input
                    data-testid="progress-pct-input"
                    type="number"
                    min={0}
                    max={100}
                    value={entry.progressPct}
                    onChange={(e) =>
                      updateEntry(entry.slot.slot_id, { progressPct: Number(e.target.value) })
                    }
                    className="w-full border border-gray-300 rounded px-2 py-1 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-500 mb-1">Remaining (min)</label>
                  <input
                    data-testid="remaining-minutes-input"
                    type="number"
                    min={1}
                    value={entry.remainingMinutes}
                    onChange={(e) =>
                      updateEntry(entry.slot.slot_id, { remainingMinutes: Number(e.target.value) })
                    }
                    className="w-full border border-gray-300 rounded px-2 py-1 text-sm"
                  />
                </div>
              </div>
            )}

            {/* Notes */}
            <textarea
              placeholder="Notes (optional)"
              value={entry.notes}
              onChange={(e) => updateEntry(entry.slot.slot_id, { notes: e.target.value })}
              rows={1}
              className="w-full border border-gray-200 rounded px-2 py-1 text-sm text-gray-600"
            />
          </div>
        ))}
      </div>

      <button
        data-testid="submit-all-button"
        onClick={handleSubmitAll}
        disabled={submitting}
        className="mt-6 w-full py-2.5 bg-blue-600 text-white rounded-lg font-medium
          hover:bg-blue-700 disabled:opacity-50"
      >
        {submitting ? 'Saving…' : 'Submit All'}
      </button>
    </div>
  )
}
