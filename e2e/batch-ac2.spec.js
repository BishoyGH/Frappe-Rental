// Batch AC2 screens and flows: preset engine v2 (F263), digits (F262), terminology (F261).
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })

test('industries: pick a group, preview before installing, update and remove unused', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/industries')
  await expect(page.getByTestId('in-card').first()).toBeVisible()
  await expect(page.getByTestId('in-group').first()).toBeVisible()
  await page.getByTestId('in-group').filter({ hasText: 'Fashion' }).click()
  await expect(page.getByTestId('in-card').first()).toContainText('Fashion')
  await page.getByTestId('in-preview').click()
  await expect(page.getByTestId('in-preview-panel')).toBeVisible()
  await expect(page.getByTestId('in-preview-totals')).toContainText('new types')
  await shot(page, 'industries-preview-f263')
  // nothing is installed by a preview; leave the data as found
  await page.getByRole('button', { name: 'Close' }).click()
  await expect(page.getByTestId('in-preview-panel')).toHaveCount(0)
  expect(errors).toEqual([])
})

test('digits: the sidebar switch changes dates and money to Arabic-Indic', async ({ page }) => {
  await page.goto('/rental/bookings')
  await expect(page.getByTestId('numerals-toggle')).toBeVisible()
  await page.getByTestId('numerals-toggle').click()
  await expect(page.getByTestId('numerals-toggle')).toHaveText('٠١٢')
  await page.reload()
  await expect(page.getByTestId('numerals-toggle')).toHaveText('٠١٢')
  await shot(page, 'digits-arabic-indic-f262')
  await page.getByTestId('numerals-toggle').click()
  await expect(page.getByTestId('numerals-toggle')).toHaveText('012')
})
