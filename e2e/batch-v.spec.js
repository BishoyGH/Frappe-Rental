// Batch V screens: import wizard (F214), accounting export (F143), scheduled reports (F132), email template editor
// (F114), help search (F216), quote currency picker in the booking form.
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })
const field = (page, id) => page.locator(`[data-testid="${id}"] input, input[data-testid="${id}"], [data-testid="${id}"] textarea, textarea[data-testid="${id}"]`)

test('import wizard maps columns and previews without saving', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/import-data')
  await field(page, 'import-text').fill('Item Name,Type\nE2E Wizard Item,E2E Type\n')
  await page.getByTestId('import-check').click()
  await expect(page.getByTestId('map-row')).toHaveCount(2)
  await expect(page.getByTestId('import-preview')).toContainText(/1 new|1 with errors/)
  await shot(page, 'import-wizard-f214')
  expect(errors).toEqual([])
})

test('accounting export shows a summary', async ({ page }) => {
  await page.goto('/rental/accounting-export')
  await expect(page.getByTestId('export-summary')).toBeVisible()
  await shot(page, 'accounting-export-f143')
})

test('scheduled reports: add one', async ({ page }) => {
  await page.goto('/rental/scheduled-reports')
  const title = `E2E weekly units ${Date.now()}`
  await field(page, 'sched-title').fill(title)
  await field(page, 'sched-recipients').fill('boss@example.com')
  await field(page, 'sched-definition').fill('{"doctype": "Rental Unit", "columns": ["name", "status"]}')
  await page.getByTestId('sched-add').click()
  await expect(page.getByTestId('sched-row').filter({ hasText: title })).toBeVisible()
  await shot(page, 'scheduled-reports-f132')
})

test('email template editor previews live', async ({ page }) => {
  await page.goto('/rental/email-templates')
  await page.getByTestId('tmpl-item').first().click()
  await field(page, 'tmpl-subject').fill('Hello {{ doc.reference_name }}')
  await expect(page.getByTestId('tmpl-preview')).toContainText('Hello')
  await shot(page, 'email-templates-f114')
})

test('help search finds the import article', async ({ page }) => {
  await page.goto('/rental/help')
  await field(page, 'help-search').fill('import csv')
  await expect(page.getByTestId('help-hit').first()).toContainText('Import')
  await page.getByTestId('help-hit').first().click()
  await expect(page.getByTestId('help-article')).toContainText('preview')
  await shot(page, 'help-f216')
})

test('booking form can quote in another currency', async ({ page }) => {
  await page.goto('/rental/bookings/new')
  await expect(page.getByTestId('quote-currency')).toBeVisible()
  await shot(page, 'booking-new-quote-currency')
})
