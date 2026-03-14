import React from 'react'
import { describe, it, expect, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { useScheduleStore } from '../../store/useScheduleStore'
import DayView from './DayView'

function resetStore() {
  useScheduleStore.setState({ daySchedule: null, weekSchedule: null, loading: false, error: null })
}

describe('DayView', () => {
  beforeEach(resetStore)

  it('renders slots after fetch', async () => {
    render(<DayView date="2026-03-14" />)
    await waitFor(() => {
      expect(screen.getAllByTestId('time-block').length).toBeGreaterThan(0)
    })
  })

  it('shows slot title', async () => {
    render(<DayView date="2026-03-14" />)
    await waitFor(() => {
      expect(screen.getByText('Review PRs')).toBeInTheDocument()
    })
  })

  it('shows slot detail panel on click', async () => {
    const { getByTestId, findByTestId } = render(<DayView date="2026-03-14" />)
    const block = await findByTestId('time-block')
    block.click()
    expect(await findByTestId('slot-detail-panel')).toBeInTheDocument()
  })

  it('work-category slot has blue color', async () => {
    render(<DayView date="2026-03-14" />)
    const block = await screen.findByTestId('time-block')
    // The slot has color_hex '#4A90E2' (blue)
    expect(block).toHaveStyle({ backgroundColor: '#4A90E2' })
  })

  it('out-of-category badge shown for out_of_category=1 slot', async () => {
    const { http, HttpResponse } = await import('msw')
    const { server } = await import('../../test/server')
    const { mockDaySchedule } = await import('../../test/handlers')
    server.use(
      http.get('/api/v1/schedule/day', () =>
        HttpResponse.json({
          ...mockDaySchedule,
          slots: [{ ...mockDaySchedule.slots[0], out_of_category: 1 }],
        })
      )
    )
    render(<DayView date="2026-03-14" />)
    expect(await screen.findByTestId('out-of-category-badge')).toBeInTheDocument()
  })
})
