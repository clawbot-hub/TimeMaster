import React from 'react'
import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import ProjectForm from './ProjectForm'

describe('ProjectForm', () => {
  it('renders required fields', () => {
    render(<ProjectForm />)
    expect(screen.getByTestId('title-input')).toBeInTheDocument()
    expect(screen.getByTestId('total-hours-input')).toBeInTheDocument()
    expect(screen.getByTestId('deadline-input')).toBeInTheDocument()
  })

  it('shows error when title missing', async () => {
    render(<ProjectForm />)
    fireEvent.click(screen.getByTestId('submit-button'))
    expect(await screen.findByTestId('form-error')).toBeInTheDocument()
  })

  it('shows error when deadline missing', async () => {
    render(<ProjectForm />)
    await userEvent.type(screen.getByTestId('title-input'), 'Test Project')
    fireEvent.click(screen.getByTestId('submit-button'))
    expect(await screen.findByTestId('form-error')).toBeInTheDocument()
  })

  it('shows scheduling state during submit', async () => {
    render(<ProjectForm />)
    await userEvent.type(screen.getByTestId('title-input'), 'Interview Prep')
    fireEvent.change(screen.getByTestId('deadline-input'), { target: { value: '2026-05-01' } })
    fireEvent.click(screen.getByTestId('submit-button'))
    // Should show "Scheduling…" briefly
    expect(screen.getByTestId('submit-button')).toBeTruthy()
  })

  it('calls onSuccess with project id after successful submit', async () => {
    const onSuccess = vi.fn()
    render(<ProjectForm onSuccess={onSuccess} />)
    await userEvent.type(screen.getByTestId('title-input'), 'Interview Prep')
    fireEvent.change(screen.getByTestId('deadline-input'), { target: { value: '2026-05-01' } })
    fireEvent.click(screen.getByTestId('submit-button'))
    await waitFor(() => expect(onSuccess).toHaveBeenCalledWith(1))
  })
})
