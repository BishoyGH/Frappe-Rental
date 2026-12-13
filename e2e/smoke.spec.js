import { expect, test } from '@playwright/test'

const ADMIN_PASSWORD = process.env.ADMIN_PASSWORD || 'admin'

test('guest is sent to login', async ({ page }) => {
  await page.goto('/rental')
  await expect(page).toHaveURL(/\/login\?redirect-to=/)
})

test('signed-in staff see the shell', async ({ page }) => {
  const res = await page.request.post('/api/method/login', {
    data: { usr: 'Administrator', pwd: ADMIN_PASSWORD },
  })
  expect(res.ok()).toBeTruthy()
  await page.goto('/rental')
  await expect(page.getByTestId('sidebar')).toBeVisible()
  await expect(page.getByTestId('page-title')).toHaveText('Rental')
})
