import React, { useEffect } from 'react'
import { useProjectStore } from '../../store/useProjectStore'

interface Props {
  projectId: number
  onEdit?: () => void
}

function ProgressRing({ pct }: { pct: number }) {
  const r = 36
  const circ = 2 * Math.PI * r
  const offset = circ - (pct / 100) * circ
  return (
    <svg width={88} height={88} data-testid="progress-ring">
      <circle cx={44} cy={44} r={r} fill="none" stroke="#e5e7eb" strokeWidth={8} />
      <circle
        cx={44}
        cy={44}
        r={r}
        fill="none"
        stroke="#3b82f6"
        strokeWidth={8}
        strokeDasharray={circ}
        strokeDashoffset={offset}
        strokeLinecap="round"
        transform="rotate(-90 44 44)"
      />
      <text
        x={44}
        y={44}
        textAnchor="middle"
        dominantBaseline="middle"
        className="text-sm font-bold fill-gray-800"
        style={{ fontSize: '14px', fontWeight: 700, fill: '#1f2937' }}
      >
        {pct.toFixed(0)}%
      </text>
    </svg>
  )
}

export default function ProjectDashboard({ projectId, onEdit }: Props) {
  const { dashboard, loading, fetchDashboard } = useProjectStore()

  useEffect(() => {
    fetchDashboard(projectId)
  }, [projectId])

  if (loading && !dashboard) {
    return <div className="p-4 text-gray-500">Loading…</div>
  }
  if (!dashboard) return null

  return (
    <div className="p-4 flex flex-col gap-4">
      <div className="flex items-center gap-4">
        <ProgressRing pct={dashboard.progress_pct} />
        <div className="flex-1">
          <div className="flex items-center gap-3">
            <h2 className="text-xl font-bold text-gray-800">{dashboard.title}</h2>
            {onEdit && (
              <button
                onClick={onEdit}
                className="px-3 py-1 text-sm bg-gray-100 text-gray-700 rounded hover:bg-gray-200"
              >
                Edit
              </button>
            )}
          </div>
          {!dashboard.on_track && (
            <span
              data-testid="at-risk-badge"
              className="inline-block mt-1 px-2 py-0.5 bg-red-100 text-red-700 text-xs font-semibold rounded-full"
            >
              At risk
            </span>
          )}
          {dashboard.on_track && (
            <span className="inline-block mt-1 px-2 py-0.5 bg-green-100 text-green-700 text-xs font-semibold rounded-full">
              On track
            </span>
          )}
        </div>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {[
          { label: 'Logged', value: `${Math.round(dashboard.logged_minutes / 60 * 10) / 10}h` },
          { label: 'Remaining', value: `${Math.round(dashboard.remaining_minutes / 60 * 10) / 10}h` },
          { label: 'Days left', value: `${dashboard.days_remaining}d` },
          { label: 'Blocks done', value: `${dashboard.blocks_completed}/${dashboard.blocks_scheduled}` },
        ].map(({ label, value }) => (
          <div key={label} className="bg-gray-50 rounded-lg p-3 text-center">
            <div className="text-xs text-gray-500">{label}</div>
            <div className="text-lg font-bold text-gray-800">{value}</div>
          </div>
        ))}
      </div>

      {dashboard.projected_completion && (
        <div className="text-sm text-gray-500">
          Projected completion:{' '}
          <span className="font-medium text-gray-700">{dashboard.projected_completion}</span>
        </div>
      )}
    </div>
  )
}
