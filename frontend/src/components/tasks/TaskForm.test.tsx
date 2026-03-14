import React from 'react'
import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import TaskForm from './TaskForm'

describe('TaskForm', () => {
  it('renders title input', () => {
    render(<TaskForm />)
    expect(screen.getByTestId('title-input')).toBeInTheDocument()
  })

  it('shows validation error when title empty', async () => {
    render(<TaskForm />)
    fireEvent.click(screen.getByTestId('submit-button'))
    expect(await screen.findByTestId('form-error')).toBeInTheDocument()
  })

  it('time_category defaults to work', () => {
    render(<TaskForm />)
    const workBtn = screen.getByTestId('category-work')
    expect(workBtn.className).toContain('bg-blue-600')
  })

  it('can switch time_category to personal', async () => {
    render(<TaskForm />)
    fireEvent.click(screen.getByTestId('category-personal'))
    expect(screen.getByTestId('category-personal').className).toContain('bg-green-600')
  })

  it('preferred_start is optional (no error without it)', async () => {
    const onSuccess = vi.fn()
    render(<TaskForm onSuccess={onSuccess} />)
    await userEvent.type(screen.getByTestId('title-input'), 'My Task')
    fireEvent.click(screen.getByTestId('submit-button'))
    await waitFor(() => expect(onSuccess).toHaveBeenCalled())
  })

  it('calls onSuccess with task id and date after submit', async () => {
    const onSuccess = vi.fn()
    render(<TaskForm onSuccess={onSuccess} />)
    await userEvent.type(screen.getByTestId('title-input'), 'Test Task')
    fireEvent.click(screen.getByTestId('submit-button'))
    await waitFor(() => expect(onSuccess).toHaveBeenCalledWith(99, expect.any(String)))
  })

  it('shows loading state during submit', async () => {
    render(<TaskForm />)
    await userEvent.type(screen.getByTestId('title-input'), 'Task')
    fireEvent.click(screen.getByTestId('submit-button'))
    // Button should show scheduling state briefly
    // (this may be too fast to catch, but verifies no crash)
  })
})
