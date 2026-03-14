import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  use: {
    baseURL: 'http://localhost:5173',
    screenshot: 'on',
    video: 'retain-on-failure',
    headless: true,
  },
  reporter: [['html', { open: 'never' }], ['list']],
  timeout: 15000,
})
