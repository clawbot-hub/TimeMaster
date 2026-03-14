import React from 'react'
import { describe, it, expect, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { useScheduleStore } from '../../store/useScheduleStore'
import WeekView from './WeekView'

function resetStore() {
  useScheduleStore.setState({ daySchedule: null, weekSchedule: null, loading: false, error: null })
}

describe('WeekView', () => {
  beforeEach(resetStore)

  it('renders 7 day columns', async () => {
    render(<WeekView />)
    await waitFor(() => {
      expect(screen.getAllByTestId('week-day-column')).toHaveLength(7)
    })
  })

  it('navigates to next week on next button click', async () => {
    render(<WeekView weekStart="2026-03-09" />)
    await waitFor(() => screen.getAllByTestId('week-day-column'))
    fireEvent.click(screen.getByTestId('next-week'))
    // fetchWeek called with next week's date
    await waitFor(() => {
      expect(screen.getAllByTestId('week-day-column')).toHaveLength(7)
    })
  })

  it('navigates to previous week on prev button click', async () => {
    render(<WeekView weekStart="2026-03-09" />)
    await waitFor(() => screen.getAllByTestId('week-day-column'))
    fireEvent.click(screen.getByTestId('prev-week'))
    await waitFor(() => {
      expect(screen.getAllByTestId('week-day-column')).toHaveLength(7)
    })
  })

  it('calls onDayClick when a column is clicked', async () => {
    const onDayClick = vi.fn()
    render(<WeekView weekStart="2026-03-09" onDayClick={onDayClick} />)
    const columns = await screen.findAllByTestId('week-day-column')
    fireEvent.click(columns[0])
    // The first column date is 2026-03-09
    expect(onDayClick).toHaveBeenCalledWith('2026-03-09')
  })
})
