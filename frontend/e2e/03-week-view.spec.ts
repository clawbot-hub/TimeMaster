import { test, expect } from '@playwright/test'

test('WeekView renders 7 day columns', async ({ page }) => {
  await page.goto('/schedule/week')
  const columns = page.locator('[data-testid="week-day-column"]')
  await expect(columns).toHaveCount(7)
})

test('WeekView shows day labels Mon through Sun', async ({ page }) => {
  await page.goto('/schedule/week')
  await expect(page.getByText('Mon')).toBeVisible()
  await expect(page.getByText('Tue')).toBeVisible()
  await expect(page.getByText('Wed')).toBeVisible()
  await expect(page.getByText('Thu')).toBeVisible()
  await expect(page.getByText('Fri')).toBeVisible()
  await expect(page.getByText('Sat')).toBeVisible()
  await expect(page.getByText('Sun')).toBeVisible()
})

test('WeekView has Prev and Next navigation buttons', async ({ page }) => {
  await page.goto('/schedule/week')
  await expect(page.getByTestId('prev-week')).toBeVisible()
  await expect(page.getByTestId('next-week')).toBeVisible()
})

test('WeekView Next button advances the week date', async ({ page }) => {
  await page.goto('/schedule/week')
  // Wait for week range to appear (format: "Mar 9 – Mar 15, 2026")
  await page.waitForSelector('[data-testid="week-grid"]')
  const initialRange = await page.getByTestId('week-range').textContent()

  await page.getByTestId('next-week').click()
  // Wait for the week range label to update (API response triggers re-render)
  await expect(page.getByTestId('week-range')).not.toHaveText(initialRange!)
})
