import React from 'react'
import { describe, it, expect, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { useProjectStore } from '../../store/useProjectStore'
import ProjectDashboard from './ProjectDashboard'

function resetStore() {
  useProjectStore.setState({ projects: [], dashboard: null, loading: false, error: null })
}

describe('ProjectDashboard', () => {
  beforeEach(resetStore)

  it('renders progress ring', async () => {
    render(<ProjectDashboard projectId={1} />)
    expect(await screen.findByTestId('progress-ring')).toBeInTheDocument()
  })

  it('shows correct progress percentage', async () => {
    render(<ProjectDashboard projectId={1} />)
    await waitFor(() => {
      expect(screen.getByText('35%')).toBeInTheDocument()
    })
  })

  it('shows on-track indicator when on_track=true', async () => {
    render(<ProjectDashboard projectId={1} />)
    await waitFor(() => {
      expect(screen.getByText('On track')).toBeInTheDocument()
    })
  })

  it('shows at-risk badge when on_track=false', async () => {
    const { http, HttpResponse } = await import('msw')
    const { server } = await import('../../test/server')
    const { mockDashboard } = await import('../../test/handlers')
    server.use(
      http.get('/api/v1/projects/:id/dashboard', () =>
        HttpResponse.json({ ...mockDashboard, on_track: false, status: 'at_risk' })
      )
    )
    render(<ProjectDashboard projectId={1} />)
    expect(await screen.findByTestId('at-risk-badge')).toBeInTheDocument()
  })
})
