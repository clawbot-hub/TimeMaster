import { test, expect } from '@playwright/test'

test('ProjectForm renders required fields', async ({ page }) => {
  await page.goto('/projects/new')
  await expect(page.getByText('New Project')).toBeVisible()
  await expect(page.getByTestId('title-input')).toBeVisible()
})

test('ProjectForm shows validation error when title empty', async ({ page }) => {
  await page.goto('/projects/new')
  await page.getByTestId('submit-button').click()
  await expect(page.getByText(/title is required/i)).toBeVisible()
})

test('ProjectForm shows validation error when deadline missing', async ({ page }) => {
  await page.goto('/projects/new')
  await page.getByTestId('title-input').fill('Test Project')
  await page.getByTestId('submit-button').click()
  await expect(page.getByText(/deadline is required/i)).toBeVisible()
})

test('ProjectForm has total hours and daily budget inputs', async ({ page }) => {
  await page.goto('/projects/new')
  const numberInputs = page.locator('input[type="number"]')
  // At least 2: total_hours + daily_budget_minutes
  await expect(numberInputs).toHaveCount(2)
})

test('ProjectForm has work/personal category toggle', async ({ page }) => {
  await page.goto('/projects/new')
  await expect(page.getByRole('button', { name: /work/i })).toBeVisible()
  await expect(page.getByRole('button', { name: /personal/i })).toBeVisible()
})

test('ProjectForm Cancel button is present', async ({ page }) => {
  await page.goto('/projects/new')
  await expect(page.getByRole('button', { name: /cancel/i })).toBeVisible()
})
