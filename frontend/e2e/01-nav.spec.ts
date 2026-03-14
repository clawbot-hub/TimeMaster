import { test, expect } from '@playwright/test'

test('NavBar renders with all links', async ({ page }) => {
  await page.goto('/')
  await expect(page.locator('nav')).toBeVisible()
  await expect(page.getByText('TimeMaster')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Day', exact: true })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Week', exact: true })).toBeVisible()
  await expect(page.getByRole('link', { name: '+ Task' })).toBeVisible()
  await expect(page.getByRole('link', { name: '+ Project' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'End of Day' })).toBeVisible()
})

test('/ redirects to /schedule/day', async ({ page }) => {
  await page.goto('/')
  await expect(page).toHaveURL(/\/schedule\/day/)
})

test('Day link navigates to /schedule/day', async ({ page }) => {
  await page.goto('/schedule/week')
  await page.getByRole('link', { name: 'Day', exact: true }).click()
  await expect(page).toHaveURL(/\/schedule\/day/)
})

test('Week link navigates to /schedule/week', async ({ page }) => {
  await page.goto('/schedule/day')
  await page.getByRole('link', { name: 'Week' }).click()
  await expect(page).toHaveURL(/\/schedule\/week/)
})

test('+ Task link navigates to /tasks/new', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: '+ Task' }).click()
  await expect(page).toHaveURL(/\/tasks\/new/)
})

test('+ Project link navigates to /projects/new', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: '+ Project' }).click()
  await expect(page).toHaveURL(/\/projects\/new/)
})

test('End of Day link navigates to /completions', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: 'End of Day' }).click()
  await expect(page).toHaveURL(/\/completions/)
})
