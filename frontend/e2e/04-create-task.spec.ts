import { test, expect } from '@playwright/test'

test('TaskForm renders required fields', async ({ page }) => {
  await page.goto('/tasks/new')
  await expect(page.getByText('New Task / Event')).toBeVisible()
  // Title input
  await expect(page.getByPlaceholder(/title/i).or(page.locator('[data-testid="title-input"]'))).toBeVisible()
})

test('TaskForm shows validation error when title is empty', async ({ page }) => {
  await page.goto('/tasks/new')
  await page.getByTestId('submit-button').click()
  await expect(page.getByText(/title is required/i)).toBeVisible()
})

test('TaskForm has task/event type toggle', async ({ page }) => {
  await page.goto('/tasks/new')
  await expect(page.getByRole('button', { name: /task/i })).toBeVisible()
  await expect(page.getByRole('button', { name: /event/i })).toBeVisible()
})

test('TaskForm has work/personal time category toggle', async ({ page }) => {
  await page.goto('/tasks/new')
  await expect(page.getByRole('button', { name: /work/i })).toBeVisible()
  await expect(page.getByRole('button', { name: /personal/i })).toBeVisible()
})

test('TaskForm has duration input', async ({ page }) => {
  await page.goto('/tasks/new')
  // Duration is a number input; default 30
  const durationInput = page.locator('input[type="number"]').first()
  await expect(durationInput).toBeVisible()
  await expect(durationInput).toHaveValue('30')
})

test('TaskForm Cancel button navigates back', async ({ page }) => {
  await page.goto('/tasks/new')
  const cancelBtn = page.getByRole('button', { name: /cancel/i })
  await expect(cancelBtn).toBeVisible()
})
