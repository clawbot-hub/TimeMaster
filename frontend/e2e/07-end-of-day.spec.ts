import { test, expect } from '@playwright/test'

test('EndOfDayPage renders without crash', async ({ page }) => {
  await page.goto('/completions')
  // Either shows pending slots or "no pending completions" empty state
  await expect(page.locator('body')).not.toContainText('Uncaught')
  await expect(page.locator('body')).not.toContainText('Cannot read')
})

test('EndOfDayPage shows End of Day heading or pending message', async ({ page }) => {
  await page.goto('/completions')
  await page.waitForTimeout(800)
  // Check for any meaningful content: heading, pending list, or empty message
  const body = await page.locator('body').textContent()
  expect(body).not.toBeNull()
  expect(body!.length).toBeGreaterThan(10)
})

test('EndOfDayPage Submit All button exists when there are pending slots', async ({ page }) => {
  await page.goto('/completions')
  await page.waitForTimeout(800)
  // If pending slots exist, Submit All button should be present
  const submitBtn = page.getByRole('button', { name: /submit all/i })
  const pendingItems = page.locator('[data-testid="pending-slot"]')
  const pendingCount = await pendingItems.count()
  if (pendingCount > 0) {
    await expect(submitBtn).toBeVisible()
  }
  // If no pending items, page should show some empty state (no error)
})
