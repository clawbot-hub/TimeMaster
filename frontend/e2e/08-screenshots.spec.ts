/**
 * Silent visual tour: visits every major route and captures a named screenshot.
 * Screenshots are saved to test-results/ and viewable via `npx playwright show-report`.
 */
import { test } from '@playwright/test'

const routes = [
  { name: 'day-view',       path: '/schedule/day' },
  { name: 'week-view',      path: '/schedule/week' },
  { name: 'task-form',      path: '/tasks/new' },
  { name: 'project-form',   path: '/projects/new' },
  { name: 'end-of-day',     path: '/completions' },
]

for (const { name, path } of routes) {
  test(`screenshot: ${name}`, async ({ page }) => {
    await page.goto(path)
    // Allow up to 1s for API calls to settle
    await page.waitForTimeout(1000)
    await page.screenshot({ path: `test-results/screenshots/${name}.png`, fullPage: true })
  })
}
