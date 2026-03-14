import { test, expect } from '@playwright/test'

test('DayView renders time grid with hour labels', async ({ page }) => {
  await page.goto('/schedule/day')
  // TimeGrid renders labels like "6am", "12pm", "10pm"
  await expect(page.getByText('6am')).toBeVisible()
  await expect(page.getByText('12pm')).toBeVisible()
  await expect(page.getByText('10pm')).toBeVisible()
})

test('DayView shows today date label in heading', async ({ page }) => {
  await page.goto('/schedule/day')
  // DayView heading shows either formatted "Fri, Mar 14" or raw ISO "2026-03-14" while loading
  const h2 = page.locator('h2').first()
  await expect(h2).not.toBeEmpty()
  const text = await h2.textContent()
  const months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
  const month = months[new Date().getMonth()]
  const year = String(new Date().getFullYear())
  expect(text).toMatch(new RegExp(`${month}|${year}`))
})

test('DayView renders grid container at correct height', async ({ page }) => {
  await page.goto('/schedule/day')
  const grid = page.locator('.relative.flex').first()
  await expect(grid).toBeVisible()
  // TimeGrid is 680px tall
  const box = await grid.boundingBox()
  expect(box?.height).toBeGreaterThan(600)
})
