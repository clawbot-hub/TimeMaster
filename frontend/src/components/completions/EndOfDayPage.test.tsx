import React from 'react'
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { useCompletionStore } from '../../store/useCompletionStore'
import EndOfDayPage from './EndOfDayPage'

function resetStore() {
  useCompletionStore.setState({ pending: [], loading: false, error: null })
}

describe('EndOfDayPage', () => {
  beforeEach(resetStore)

  it('shows pending slots', async () => {
    render(<EndOfDayPage />)
    expect(await screen.findAllByTestId('pending-slot-card')).toHaveLength(1)
  })

  it('shows slot title', async () => {
    render(<EndOfDayPage />)
    await screen.findAllByTestId('pending-slot-card')
    expect(screen.getByText('Old Task')).toBeInTheDocument()
  })

  it('shows empty state when no pending', async () => {
    const { http, HttpResponse } = await import('msw')
    const { server } = await import('../../test/server')
    server.use(http.get('/api/v1/completions/pending', () => HttpResponse.json([])))
    render(<EndOfDayPage />)
    await waitFor(() => {
      expect(screen.getByText("You're all caught up!")).toBeInTheDocument()
    })
  })

  it('has submit all button', async () => {
    render(<EndOfDayPage />)
    await screen.findAllByTestId('pending-slot-card')
    expect(screen.getByTestId('submit-all-button')).toBeInTheDocument()
  })

  it('calls submit for each slot on submit all', async () => {
    render(<EndOfDayPage />)
    await screen.findAllByTestId('pending-slot-card')
    fireEvent.click(screen.getByTestId('submit-all-button'))
    // After submit, pending list clears (MSW returns 201)
    await waitFor(() => {
      expect(screen.getByText("You're all caught up!")).toBeInTheDocument()
    })
  })

  it('partial status shows progress and remaining fields', async () => {
    render(<EndOfDayPage />)
    await screen.findAllByTestId('pending-slot-card')
    fireEvent.click(screen.getByTestId('status-partial'))
    expect(screen.getByTestId('progress-pct-input')).toBeInTheDocument()
    expect(screen.getByTestId('remaining-minutes-input')).toBeInTheDocument()
  })
})
